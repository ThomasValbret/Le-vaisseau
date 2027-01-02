"""Reproduire l'archive du Playtest C avec Python 3.12 depuis un commit Git.

Usage de distribution uniquement. Le jeu extrait n'a pas besoin de Git.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import re
import subprocess
from zipfile import ZipFile, ZipInfo


def git(*args):
    return subprocess.check_output(["git", *args])


def fichiers(commit):
    entrees = git("ls-tree", "-rz", "--full-tree", commit).split(b"\0")
    with subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as flux:
        try:
            for entree in filter(None, entrees):
                meta, nom = entree.split(b"\t", 1)
                mode, type_, oid = meta.split()
                chemin = nom.decode("utf-8")
                if (type_ != b"blob" or mode not in (b"100644", b"100755")
                        or any(p in ("", ".", "..", ".git", "__pycache__", ".env", ".ssh")
                               for p in chemin.split("/"))
                        or re.search(r"(^|/)partie[^/]*\.json$|\.(pyc|pem|key|log)$", chemin, re.I)
                        or "\\" in chemin or chemin == "MANIFESTE.txt"):
                    raise ValueError(f"Chemin à vérifier avant publication, {chemin}")
                flux.stdin.write(oid + b"\n")
                flux.stdin.flush()
                identite, genre, taille = flux.stdout.readline().split()
                donnees = flux.stdout.read(int(taille))
                if (identite != oid or genre != b"blob" or len(donnees) != int(taille)
                        or flux.stdout.read(1) != b"\n"):
                    raise ValueError(f"Lecture incomplète de {chemin}")
                yield chemin, int(mode, 8), donnees
        finally:
            flux.stdin.close()


def ajouter(archive, chemin, mode, donnees):
    info = ZipInfo("Le-Vaisseau/" + chemin, (2027, 1, 2, 0, 0, 0))
    info.create_system = 3
    info.external_attr = mode << 16
    archive.writestr(info, donnees)


def construire(ref, cible):
    commit, arbre = git("log", "-1", "--format=%H %T", "--end-of-options", ref, "--").decode().split()
    notices = ["Le Vaisseau · Playtest C — Monde vivant", f"Commit {commit}", f"Arbre {arbre}",
               "Ouvrir DEMARRER.txt. Aucune sauvegarde de joueur fournie.", "",
               "SHA-256 de chaque fichier de l’arbre Git. Seul ce manifeste est ajouté.", ""]
    with ZipFile(cible, "x") as archive:
        for chemin, mode, contenu in fichiers(commit):
            ajouter(archive, chemin, mode, contenu)
            notices.append(f"{sha256(contenu).hexdigest()}  {chemin}")
        manifeste = ("\n".join(notices) + "\n").encode()
        ajouter(archive, "MANIFESTE.txt", 0o100644, manifeste)
    with ZipFile(cible) as lecture:
        if lecture.testzip() is not None or len(set(lecture.namelist())) != len(lecture.namelist()):
            raise ValueError("Archive invalide")
        for chemin, mode, contenu in fichiers(commit):
            info = lecture.getinfo("Le-Vaisseau/" + chemin)
            if info.external_attr >> 16 != mode or lecture.read(info) != contenu:
                raise ValueError(f"Contenu différent, {chemin}")
        if lecture.read("Le-Vaisseau/MANIFESTE.txt") != manifeste:
            raise ValueError("Manifeste invalide")
        print(commit, arbre, len(lecture.namelist()) - 1, "blobs")
    print("SHA-256", sha256(cible.read_bytes()).hexdigest(), cible)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("commit")
    p.add_argument("zip", type=Path)
    opt = p.parse_args()
    construire(opt.commit, opt.zip)
