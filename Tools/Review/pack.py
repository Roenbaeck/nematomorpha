"""Print the new lines and the sound of the family film on the kitchen table."""
import json
import subprocess
import numpy as np
from scipy import signal
import soundfile as sf
from voices import lines, root, work
from articulation import TAKES, curves
from mix import R, in_kitchen, rms

stage = root / "Sources/Kitchen/Stage"
out = stage / "Review"
# Hundredths of a second, aligned with the retained WAVs using PocketSphinx.
# CH uses the same rounded sibilant pose as JH.
TAKES.update(
    under="38K 47AE 51N 55W 60IY 66W 76AA 86JH 96IH 99T 102AH 107G 117EH 130N 144- "
          "205S 223T 229AA 242P 247IH 251T 256W 261EH 265N 269M 273AY 279HH 297EH "
          "301D 306G 315OW 322Z 331AH 338N 343D 348ER 376-",
    surface="36N 44AW 54S 75T 82AA 98P 104IH 117T 124W 129EH 133N 138AY 146K "
            "160AH 163M 170B 173AE 185K 195AH 218P 232-",
    maj="38HH 53AE 57D 60HH 63IY 75AO 82L 89R 94EH 97D 101IY 109S 120P 127OW "
        "137K 145AH 148N 154T 162AH 165M 177AY 196B 202AY 215DH 221EH 234N 252-",
    hear="36K 46AE 49N 55Y 63UW 66HH 78IY 84R 92EH 95N 100IY 106W 111AH 116N "
         "121T 131AO 139K 149IH 153NG 167-",
)


def print_sound(key, who, samples):
    stereo = np.stack([in_kitchen(samples, who, ch) for ch in range(2)], axis=1)
    stereo = stereo[:len(samples)]
    stereo *= min(.89 / np.max(abs(stereo)), 1.05)
    stereo[-360:] *= np.linspace(1, 0, 360)[:, None]
    wav = work / (key + ".wav")
    sf.write(wav, stereo, R)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "alac",
                    str(out / (key + ".m4a"))], check=True)
    print(key, len(samples)/R, "seconds, rms", round(rms(stereo), 4))


def pack():
    out.mkdir(parents=True, exist_ok=True)
    cues = {}
    for key, (who, text) in lines.items():
        a, rate = sf.read(work / "raw" / (key + ".wav"))
        assert rate == R
        a = signal.sosfilt(signal.butter(2, 70, "highpass", fs=R, output="sos"), a)
        a *= min(.103 / rms(a), .805 / abs(a).max()) * .92
        a[:240] *= np.linspace(0, 1, 240)
        a[-480:] *= np.linspace(1, 0, 480)
        # Keep the end of "then" clear of the cut to the next question.
        if key == "maj":
            a = np.pad(a, (0, 6000))
        lips = curves(key, a) if who == "elin" else []
        cues[key] = dict(id=key, actor=who, text=text, start=0, end=len(a)/R, lips=lips)
        print_sound(key, who, a)
    (out / "Cues.json").write_text(json.dumps(cues, ensure_ascii=False) + "\n")

    # The complete original take. Keep its sample indices, including the scrape
    # and both knocks. Give the tiny loudspeaker some presence in the room.
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(stage / "Pier/Take.m4a"),
                                   "-ar", str(R), "-ac", "2", "-f", "f32le", "-"])
    take = np.frombuffer(raw, "<f4").reshape(-1, 2).mean(axis=1)
    assert len(take) == 14 * R
    phone = signal.sosfilt(signal.butter(3, [315, 6100], "bandpass", fs=R, output="sos"), take)
    phone = np.tanh(phone * 3.2) * .32
    print_sound("Recording", "elin", phone)


if __name__ == "__main__":
    pack()
