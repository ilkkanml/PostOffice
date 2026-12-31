# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a brief, dry candy-wrapper crinkle connect the ending and the next shift?
"""Original mono foley. Run with -run=pythonscript -PostBuild for the editor import.
A second run with -WrapperVerify only loads and checks the saved SoundWave.
"""
from array import array
import math
from pathlib import Path
import random
import wave

RATE = 44100
LENGTH = round(.64 * RATE)
NAME = 'ShiftWrapper'
DESTINATION = '/Game/Postal/Sounds'
SOURCE = Path(__file__).resolve().parents[2] / 'SourceArt' / 'Sounds' / (NAME + '.wav')


def samples():
    """Squeeze, release, then let a few residual creases spring back."""
    rng = random.Random(371729)
    mix = [0.] * LENGTH
    for start, duration, weight, count in ((.018, .184, 1., 65), (.236, .232, .77, 72),
                                            (.476, .107, .31, 17)):
        # A band of light finger friction under each cluster of buckling folds.
        offset = round(start * RATE)
        size = round(duration * RATE)
        bass = high = 0.
        for i in range(size):
            noise = rng.uniform(-1., 1.)
            high += .61 * (noise - high)
            bass += .17 * (high - bass)
            env = math.sin(math.pi * i / size) ** 1.5
            mix[offset+i] += weight * .14 * env * (high - bass)

        # Each crease radiates a different, very short broadband snap. Vary
        # both the sheet stiffness and the brief resonances with each fold.
        for _ in range(count):
            phase = rng.triangular(0., 1., .43)
            begin = offset + round(size * phase)
            decay = rng.uniform(.0011, .0058)
            width = rng.uniform(.38, .9)
            energy = weight * (.15 + rng.random()**2) * math.sin(math.pi * phase)
            modes = [(math.tau * rng.uniform(a, b) / RATE, rng.uniform(0., math.tau))
                     for a, b in ((680, 1750), (2100, 4100), (5100, 9700))]
            low = bright = 0.
            for i in range(min(LENGTH - begin, round(7 * decay * RATE))):
                t = i / RATE
                noise = rng.uniform(-1., 1.)
                bright += width * (noise - bright)
                low += .19 * (bright - low)
                grain = sum(math.sin(i * hz + phi) for hz, phi in modes)
                impulse = min(1., t / .00025) * math.exp(-t / decay)
                mix[begin+i] += energy * impulse * (bright - low + .13 * grain)

    # Round the sharpest peaks and keep headroom for the other room sounds.
    curve = [math.tanh(v * 1.8) for v in mix]
    gain = 25800 / max(map(abs, curve))
    return array('h', (round(v * gain) for v in curve))


def source_wave():
    """Produce deterministic signed 16-bit PCM without overwriting source art."""
    pcm = samples()
    if not SOURCE.exists():
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(SOURCE), 'wb') as out:
            out.setparams((1, 2, RATE, 0, 'NONE', ''))
            out.writeframes(pcm.tobytes())
    with wave.open(str(SOURCE), 'rb') as src:
        if src.getparams()[:4] != (1, 2, RATE, LENGTH) or src.readframes(LENGTH) != pcm.tobytes():
            raise ValueError('Existing source does not match generated foley')


def build():
    """Import only the new effect and confirm its metadata through Unreal."""
    import unreal as u
    path = DESTINATION + '/' + NAME
    verify = '-WrapperVerify' in u.SystemLibrary.get_command_line().split()
    if not verify and not u.EditorAssetLibrary.does_asset_exist(path):
        source_wave()
        task = u.AssetImportTask()
        task.automated = True
        task.save = True
        task.filename = str(SOURCE)
        task.destination_path = DESTINATION
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    sound = u.load_asset(path)
    if not isinstance(sound, u.SoundWave):
        raise RuntimeError('Cannot load wrapper SoundWave')
    duration = sound.get_editor_property('duration')
    channels = sound.get_editor_property('num_channels')
    if abs(duration - LENGTH / RATE) > .002 or channels != 1:
        raise ValueError((duration, channels))
    u.log(f'WRAPPER VERIFIED {path} duration={duration:.3f} channels={channels} reload={verify}')


if __name__ == '__main__':
    build()
