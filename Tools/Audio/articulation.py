"""Turn Elin's recorded English sounds into continuous, seekable facial curves."""
import numpy as np

# Acoustic onsets, hundredths of a second from each untrimmed WAV. Initial
# English alignment from PocketSphinx, with hand corrections to the recordings.
# A final dash starts the release. Preserve the lead-in and breath at the tail.
TAKES = {
    'pier': '5F 14R 18AH 21M 27DH 31IY 35K 48IY 62AO 77S 88K 96Y 104UW 111K 123AE 131N 135T 138S 148IY 160OW 164V 169ER 175DH 180AH 192EH 199JH 208AH 211V 216DH 220AH 224P 238IH 250R 270-',
    'jump': '36HH 42IY 48K 59UH 62D 65AH 69V 73S 84IY 94N 99M 103IY 112JH 129AH 139M 146P 151AH 156N 160D 163M 172IH 177S 187T 193M 197IY 205K 217AH 221M 227IH 230NG 239AH 255P 265-',
    'looking': '35AY 44W 50AH 54Z 63L 74UH 78K 86IH 89NG 100AE 105T 108Y 120UW 141-',
    'hair': '38AY 50TH 66AO 75T 80AY 83HH 96AE 102D 105HH 118OW 122L 131D 136AH 139V 143HH 146IH 150Z 159HH 171EH 186R 205-',
    'water': '39AY 49HH 61AE 66D 69M 74AY 83F 101EY 118S 130IH 133N 139DH 143AH 147W 158AO 171T 175ER 208-',
    'collar': '37AY 45K 54UH 57D 63S 76IY 88IH 93T 98K 112AH 115M 121IH 124NG 134AW 147T 150F 158R 161AH 164M 172AH 180N 185D 189ER 194DH 200AH 205B 210AE 224K 232AH 235V 239HH 242IH 245Z 254K 269AA 280L 290ER 310-',
    'plait': '35L 41AY 52K 62W 65IH 69N 75Y 83UW 91- 98AH 109N 122D 129UW 143AH 149B 162R 173EY 199D 210-',
    'sand': '40DH 49EH 58N 64DH 67EY 74G 83AA 94T 97IH 101M 110AH 118P 125AA 133N 138T 145UW 148DH 154AH 157S 172AE 195N 202D 214-',
    'holding': '39AY 48W 54AH 58Z 62S 74T 81IH 86L 96HH 106OW 112L 118D 122IH 125NG 137IH 147T 159-',
    'opened': '38AY 50OW 61P 67AH 72N 78D 84M 89AY 98HH 116AE 129N 137D 145-',
    'moving': '35IH 43T 46W 51AH 55Z 64M 73UW 85V 91IH 98NG 113-',
}

# Jaw opening, funnel, sideways pull, upper lip lift and tongue tip height.
# Positive tongue values lift behind the incisors. TH comes forward instead.
POSES = {
    'AA AH': (.32, .03, .14, .24, 0),
    'AY AW': (.33, .03, .29, .41, 0),
    'AE': (.35, 0, .48, .47, 0),
    'EH EY': (.235, 0, .48, .51, 0),
    'IY Y': (.115, 0, .60, .54, .09),
    'IH': (.175, 0, .36, .34, .10),
    'UW W': (.094, .82, 0, .04, .02),
    'UH': (.16, .43, .0, .04, .05),
    'AO OW': (.26, .59, 0, .08, .03),
    'R ER': (.155, .31, .035, .10, .45),
    'S Z': (.056, .015, .27, .61, .50),
    'JH': (.091, .4, .04, .27, .43),
    'L': (.185, .015, .16, .33, .98),
    'N D T': (.105, 0, .18, .37, .88),
    'DH TH': (.127, 0, .14, .46, -.93),
    'K G NG': (.15, 0, .16, .18, .04),
    'F V': (.087, 0, .15, .55, 0),
    'P B M': (.013, 0, 0, 0, 0),
    'HH': (.22, .025, .09, .11, 0),
    '-': (0, 0, 0, 0, 0),
}
TARGET = {p: v for group, v in POSES.items() for p in group.split()}


def curves(key, samples):
    # The jaw and cheeks anticipate vowels. The lips can interrupt either
    # shape with a fast closure while the tongue continues underneath.
    times = np.arange(0, len(samples), 400) / 24000
    spans = []
    for mark in TAKES[key].split():
        name = mark.lstrip('0123456789')
        spans.append((int(mark[:-len(name)]) / 100, name))
    if abs(times[-1] - spans[-1][0]) > 1 or times[-1] < spans[-1][0]:
        raise ValueError(f'Check the phonetic timing for {key}')

    weights = np.zeros((len(times), 5))
    tracks = np.zeros_like(weights)
    seal, tuck = np.zeros((2, len(times)))
    emphasis = np.zeros_like(times)
    def ramp(x):
        t = np.clip(x, 0, 1)
        return t*t*(3-2*t)
    for (a, name), (b, following) in zip(spans, spans[1:]):
        if name == '-':
            continue
        mid = (a+b)/2
        # The vowel energy modulates effort within each syllable. No
        # frame-to-frame amplitude following, even on a noisy S or breath.
        level = np.mean(samples[int(a*24000):int(b*24000)]**2)**.5
        effort = np.clip((level/.106)**.46, .42, 1.15)
        pose = np.array(TARGET[name])
        vowel = name[0] in 'AEIOU'
        pose[0] *= .58 + .42*effort
        if vowel:
            emphasis = np.maximum(emphasis, effort*np.exp(-((times-mid+.026)/.118)**2))
        # Smooth overlap, with distinct anticipation for rounding and tongue.
        centre = mid - np.array([.032, .046, .025, .023, .017])
        widths = np.array([.043, .048, .058, .047, .035])
        widths = np.hypot(widths, (b-a)*.30)
        weight = np.exp(-.5*((times[:, None]-centre)/widths)**2)
        weight *= 1.25 if vowel else 1
        if name in ('W','UW','OW','AO','UH'):
            weight[:,1] *= 2.4
        if name in ('S','Z','T','D','N','TH','DH','L'):
            weight[:,[0,4]] *= 1.6
        weights += weight
        tracks += weight * pose
        if name in ('M','P','B'):
            # Start releasing into OO before the acoustic boundary. MP in
            # "jump" stays closed across both consonants.
            release = .005 if following == 'UW' else .032
            pulse = ramp((times-a+.068)/.057)*ramp((b+release-times)/.058)
            seal = np.maximum(seal, pulse)
        elif name in ('F','V'):
            pulse = ramp((times-a+.066)/.065)*ramp((b+.045-times)/.067)
            tuck = np.maximum(tuck, pulse)

    # Lift the jaw into a phrase and settle after it over several frames.
    # Give the lip corners a longer release than the tongue.
    tracks /= np.maximum(weights, .018)
    start = ramp((times-spans[0][0]+.124)/.145)
    end = spans[-1][0]
    tracks *= start[:,None]*ramp((end+.114-times[:,None])/np.array([.18,.19,.23,.18,.15]))
    jaw, funnel, wide, lift, tongue = tracks.T
    tuck *= 1-seal
    jaw = (jaw*(1-tuck)+.082*tuck)*(1-seal)
    lift = (lift*(1-tuck)+.62*tuck)*(1-seal)
    wide *= (1-.84*seal)*(1-.78*funnel)
    funnel *= (1-.78*seal)*(1-.89*tuck)
    # Quieter after the reveal. She still forms the consonants distinctly.
    quiet = {'opened':.86,'holding':.86,'moving':.81}.get(key,1)
    result = np.stack([jaw*quiet, funnel, wide, seal, tuck, lift, tongue, emphasis*quiet], axis=1)
    # Smooth the surrounding tissue while preserving full contact at stops.
    for column in (0,1,2,5,7):
        result[:,column] = np.convolve(result[:,column], [.17,.66,.17], mode='same')
    result[:,0] *= 1-seal**4
    # Provide an exact neutral pose outside the recording, including a seek.
    result *= (ramp(times/.066)*ramp((times[-1]-times)/.092))[:,None]
    return np.round(result, 4).tolist()
