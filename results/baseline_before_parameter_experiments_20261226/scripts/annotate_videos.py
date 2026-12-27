"""Outil d'annotation des épisodes de fatigue sur vidéos (OpenCV).

Écrit exactement le format attendu par scripts/evaluate_annotated_videos.py :
    data/annotations.csv       -> video,episode_start_s,episode_end_s
    data/video_metadata.csv    -> video,person_id,glasses,lighting,notes   (fichier en plus)

Une vidéo SANS épisode est enregistrée avec deux temps vides (touche N).
Les chemins sont relatifs à --root (par défaut le dossier courant), avec des "/".

Touches (fenêtre vidéo active) :
    ESPACE  lecture / pause           A / D   -1 s / +1 s
    J / L   -5 s / +5 s               , / .   image précédente / suivante (en pause)
    + / -   vitesse x2 / x0,5         M       marquer DÉBUT puis FIN d'un épisode
    U       annuler le dernier épisode (ou le début en attente)
    N       cette vidéo n'a AUCUN épisode
    S       enregistrer et passer à la suivante
    K       passer sans rien changer      Q   quitter (le travail déjà enregistré est conservé)
Exemples :
    python scripts/annotate_videos.py --videos data/videos
    python scripts/annotate_videos.py --videos DSM_Dataset-HDTV720 --sample-per-group 4
"""
import argparse
import csv
import os
import random
import sys
from pathlib import Path

ANN_FIELDS = ["video", "episode_start_s", "episode_end_s"]
META_FIELDS = ["video", "person_id", "glasses", "lighting", "notes"]
VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv", ".m4v"}
MIN_EPISODE_S = 0.2
NO_KEY = 255


# ----------------------------------------------------------------------------- fichiers CSV
def to_rel(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _atomic_write(path, fields, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def load_annotations(path):
    """-> {video: [(start, end), ...]} ; liste vide = vidéo annotée sans épisode."""
    ann = {}
    path = Path(path)
    if not path.exists():
        return ann
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            v = (r.get("video") or "").strip()
            if not v:
                continue
            ann.setdefault(v, [])
            s, e = (r.get("episode_start_s") or "").strip(), (r.get("episode_end_s") or "").strip()
            if s and e:
                ann[v].append((float(s), float(e)))
    return ann


def save_annotations(path, ann):
    rows = []
    for v in sorted(ann):
        eps = sorted(ann[v])
        if not eps:
            rows.append({"video": v, "episode_start_s": "", "episode_end_s": ""})
        for s, e in eps:
            rows.append({"video": v, "episode_start_s": f"{s:.2f}", "episode_end_s": f"{e:.2f}"})
    _atomic_write(path, ANN_FIELDS, rows)


def load_metadata(path):
    meta = {}
    path = Path(path)
    if path.exists():
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if (r.get("video") or "").strip():
                    meta[r["video"].strip()] = {k: (r.get(k) or "") for k in META_FIELDS[1:]}
    return meta


def save_metadata(path, meta):
    _atomic_write(path, META_FIELDS, [{"video": v, **meta[v]} for v in sorted(meta)])


def validate_episode(start, end, existing):
    """Retourne un message d'erreur, ou None si l'épisode est valide."""
    if end - start < MIN_EPISODE_S:
        return f"épisode trop court (< {MIN_EPISODE_S} s)"
    for s, e in existing:
        if start < e and end > s:
            return f"chevauche l'épisode {s:.2f}-{e:.2f}"
    return None


# ----------------------------------------------------------------------------- sélection des vidéos
def list_videos(paths):
    out = []
    for p in paths:
        p = Path(p)
        if p.is_file() and p.suffix.lower() in VIDEO_EXT:
            out.append(p)
        elif p.is_dir():
            out += [q for q in p.rglob("*") if q.is_file() and q.suffix.lower() in VIDEO_EXT]
    return sorted(set(out))


def select_per_group(videos, per_group, seed=42):
    """Garde `per_group` vidéos par dossier parent (tirage reproductible)."""
    if not per_group:
        return list(videos)
    groups = {}
    for v in videos:
        groups.setdefault(v.parent.as_posix(), []).append(v)
    rng = random.Random(seed)
    chosen = []
    for g in sorted(groups):
        lst = sorted(groups[g])
        chosen += sorted(rng.sample(lst, min(per_group, len(lst))))
    return sorted(chosen)


# ----------------------------------------------------------------------------- logique d'une session
class Session:
    SPEEDS = [0.25, 0.5, 1.0, 2.0, 4.0]

    def __init__(self, fps, n_frames, episodes=None):
        self.fps = fps if fps and fps > 1 else 25.0
        self.n_frames = max(1, int(n_frames))
        self.frame = 0
        self.episodes = sorted(episodes or [])
        self.pending = None
        self.no_episode = False
        self.paused = True
        self.speed_idx = 2
        self.msg = ""

    @property
    def time_s(self):
        return self.frame / self.fps

    @property
    def speed(self):
        return self.SPEEDS[self.speed_idx]

    def _clamp(self):
        self.frame = min(max(0, self.frame), self.n_frames - 1)

    def seek_s(self, delta):
        self.frame += int(round(delta * self.fps))
        self._clamp()

    def step(self, n):
        self.frame += n
        self._clamp()

    def advance(self):
        self.step(max(1, int(self.speed)))
        if self.frame >= self.n_frames - 1:
            self.paused = True

    def mark(self):
        t = self.time_s
        if self.pending is None:
            self.pending = t
            self.msg = f"DEBUT marque a {t:.2f} s - avance puis M pour la FIN"
            return
        start, end = sorted((self.pending, t))
        err = validate_episode(start, end, self.episodes)
        if err:
            self.msg = f"REFUSE : {err}"
            return
        self.episodes = sorted(self.episodes + [(start, end)])
        self.pending, self.no_episode = None, False
        self.msg = f"episode ajoute {start:.2f}-{end:.2f} s"

    def undo(self):
        if self.pending is not None:
            self.pending, self.msg = None, "debut en attente annule"
        elif self.episodes:
            s, e = self.episodes.pop()
            self.msg = f"episode {s:.2f}-{e:.2f} supprime"

    def toggle_no_episode(self):
        if self.episodes or self.pending is not None:
            self.msg = "REFUSE : des episodes existent (U pour annuler)"
            return
        self.no_episode = not self.no_episode
        self.msg = "video SANS episode" if self.no_episode else "marque 'sans episode' retire"

    def can_save(self):
        return self.pending is None and (bool(self.episodes) or self.no_episode)

    def handle_key(self, key):
        """Retourne None, 'save', 'skip' ou 'quit'."""
        if key == NO_KEY or key < 0:
            return None
        c = chr(key).lower() if key < 128 else ""
        if c == " ":
            self.paused = not self.paused
        elif c == "a":
            self.seek_s(-1)
        elif c == "d":
            self.seek_s(1)
        elif c == "j":
            self.seek_s(-5)
        elif c == "l":
            self.seek_s(5)
        elif c == ",":
            self.paused = True
            self.step(-1)
        elif c == ".":
            self.paused = True
            self.step(1)
        elif c == "+":
            self.speed_idx = min(self.speed_idx + 1, len(self.SPEEDS) - 1)
        elif c == "-":
            self.speed_idx = max(self.speed_idx - 1, 0)
        elif c == "m":
            self.mark()
        elif c == "u":
            self.undo()
        elif c == "n":
            self.toggle_no_episode()
        elif c == "s":
            if self.can_save():
                return "save"
            self.msg = "REFUSE : marque au moins un episode, ou N (sans episode)"
        elif c == "k":
            return "skip"
        elif c == "q":
            return "quit"
        return None


# ----------------------------------------------------------------------------- lecture vidéo + interface
class Player:
    def __init__(self, path):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            raise IOError(f"impossible d'ouvrir {path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
        self.n_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.last_idx, self.last_frame = -2, None

    def get(self, idx):
        if idx == self.last_idx and self.last_frame is not None:
            return self.last_frame
        if idx != self.last_idx + 1:
            self.cap.set(self.cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = self.cap.read()
        if not ok:
            return None
        self.last_idx, self.last_frame = idx, frame
        return frame

    def close(self):
        self.cap.release()


class CvUI:
    def __init__(self, title="Annotation DMS"):
        import cv2
        self.cv2, self.title = cv2, title

    def show(self, frame):
        self.cv2.imshow(self.title, frame)

    def key(self, delay_ms):
        return self.cv2.waitKey(max(1, int(delay_ms))) & 0xFF

    def close(self):
        self.cv2.destroyAllWindows()


def _draw(cv2, frame, sess, rel, idx_info):
    h, w = frame.shape[:2]
    scale = 900.0 / w if w > 900 else 1.0
    if scale != 1.0:
        frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
    bar = frame.copy()
    cv2.rectangle(bar, (0, 0), (frame.shape[1], 118), (0, 0, 0), -1)
    frame = cv2.addWeighted(bar, 0.6, frame, 0.4, 0)
    state = "PAUSE" if sess.paused else f"LECTURE x{sess.speed:g}"
    rec = (160, 255, 160) if sess.pending is None else (80, 80, 255)
    cv2.putText(frame, f"{rel}  [{idx_info}]", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"t = {sess.time_s:7.2f} s   image {sess.frame}   {state}", (10, 46),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)
    eps = "  ".join(f"[{s:.1f}-{e:.1f}]" for s, e in sess.episodes) or "(aucun)"
    tag = "SANS EPISODE" if sess.no_episode else eps
    cv2.putText(frame, f"episodes : {tag}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, rec, 1)
    if sess.pending is not None:
        cv2.putText(frame, f"EPISODE EN COURS depuis {sess.pending:.2f} s -> M pour la FIN", (10, 92),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 80, 255), 2)
    cv2.putText(frame, sess.msg, (10, 112), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1)
    return frame


def annotate_video(video_path, rel, episodes, ui, idx_info="", player_cls=Player, draw=True):
    """Boucle d'annotation d'une vidéo. Retourne (action, Session)."""
    player = player_cls(video_path)
    sess = Session(player.fps, player.n_frames, episodes)
    try:
        while True:
            frame = player.get(sess.frame)
            if frame is None:                      # compteur d'images inexact : on borne la vidéo
                if sess.frame > 0:
                    sess.n_frames = sess.frame
                    sess.frame -= 1
                    sess.paused = True
                    continue
                raise IOError("aucune image lisible")
            if draw:
                import cv2
                ui.show(_draw(cv2, frame, sess, rel, idx_info))
            delay = (1000.0 / sess.fps) / min(sess.speed, 1.0)
            action = sess.handle_key(ui.key(30 if sess.paused else delay))
            if action:
                return action, sess
            if not sess.paused:
                sess.advance()
    finally:
        player.close()


def ask_metadata(rel, prev, input_fn=input):
    print(f"\n--- Métadonnées de {rel} (Entrée = valeur par défaut) ---")
    out = {}
    for key, label in (("person_id", "Personne (ex. P01)"), ("glasses", "Lunettes (oui/non)"),
                       ("lighting", "Éclairage (normal/faible/nuit)"), ("notes", "Notes")):
        default = prev.get(key, "")
        ans = input_fn(f"{label} [{default}] : ").strip()
        out[key] = ans or default
    return out


def main(argv=None, ui=None, input_fn=input):
    ap = argparse.ArgumentParser(description="Annotation des épisodes de fatigue (voir l'en-tête du fichier).")
    ap.add_argument("--videos", nargs="+", default=["data/videos"], help="dossiers ou fichiers vidéo")
    ap.add_argument("--root", default=".", help="racine du projet (chemins relatifs dans les CSV)")
    ap.add_argument("--annotations", default="data/annotations.csv")
    ap.add_argument("--metadata", default="data/video_metadata.csv")
    ap.add_argument("--sample-per-group", type=int, default=0, help="n'annoter que K vidéos par dossier (tirage reproductible)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--redo", action="store_true", help="ré-annoter aussi les vidéos déjà annotées")
    ap.add_argument("--no-metadata", action="store_true", help="ne pas demander personne/lunettes/éclairage")
    a = ap.parse_args(argv)

    root = Path(a.root)
    ann_path, meta_path = Path(a.annotations), Path(a.metadata)
    if not ann_path.is_absolute():
        ann_path = root / ann_path
    if not meta_path.is_absolute():
        meta_path = root / meta_path
    videos = select_per_group(list_videos([root / v if not Path(v).is_absolute() else v for v in a.videos]),
                              a.sample_per_group, a.seed)
    if not videos:
        sys.exit("Aucune vidéo trouvée.")
    ann, meta = load_annotations(ann_path), load_metadata(meta_path)
    todo = [v for v in videos if a.redo or to_rel(v, root) not in ann]
    print(f"{len(videos)} vidéos retenues, {len(todo)} à annoter, {len(videos) - len(todo)} déjà faites.")
    if not todo:
        return 0

    ui = ui or CvUI()
    prev_meta = {}
    try:
        for i, v in enumerate(todo, 1):
            rel = to_rel(v, root)
            action, sess = annotate_video(v, rel, ann.get(rel, []), ui, f"{i}/{len(todo)}")
            if action == "quit":
                break
            if action == "skip":
                continue
            ann[rel] = sess.episodes
            save_annotations(ann_path, ann)
            if not a.no_metadata:
                meta[rel] = ask_metadata(rel, meta.get(rel, prev_meta), input_fn)
                prev_meta = meta[rel]
                save_metadata(meta_path, meta)
            print(f"enregistré : {rel} ({len(sess.episodes)} épisode(s))")
    finally:
        ui.close()
    n_ep = sum(len(e) for e in ann.values())
    print(f"\nBilan : {len(ann)} vidéos annotées, {n_ep} épisodes -> {ann_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())