# Hindi Caption Tool

Free, offline captions for Hindi short videos (Reels / Shorts).

Bahut se Hindi creators ke paas script hoti hai, lekin caption banane ke
liye paid app ya coin wala tool maangta hai. Ye chhota sa tool plain-text
script ko saaf, padhne layak **SRT / WebVTT / JSON** captions mein badal
deta hai — Devanagari aur Roman Hindi dono mein. Koi internet nahi, koi
API key nahi, koi paisa nahi.

## Kya karta hai

- Script ko chhote caption screens mein todta hai (default: zyada se
  zyada 32 characters / 7 words per screen — vertical video ke liye sahi)
- Har caption ka time narration ki speed (words per minute) se andaza
  lagata hai; chhoti line ko bhi padhne ka time milta hai
- Devanagari shabd kabhi beech se nahi todta
- faster-whisper jaise transcription JSON segments ko bhi dobara
  readable chunks mein baant deta hai, asli timing ke saath
- Output: `.srt` (YouTube/Instagram upload, ffmpeg burn-in), `.vtt`
  (web player), `.json` (apne editor ke liye)

## Install / chalana

Python 3.10+ chahiye. Koi dependency nahi hai.

```bash
git clone <is repo ka URL>
cd hindi-caption-tool
python3 -m hindi_caption_tool examples/sample-script.txt -o captions.srt
```

Ya pip se:

```bash
pip install .
hindi-captions script.txt -o captions.srt
```

## Udaaharan

`script.txt`:

```text
रुको! Bank teen din band rahega, lekin UPI aur ATM chalu rahenge.
Paisa atkega kya? Sach jaano, aur ye video ghar walon ko bhejo.
```

```bash
hindi-captions script.txt -o captions.srt --max-chars 32 --wpm 130
```

`captions.srt`:

```srt
1
00:00:00,000 --> 00:00:01,200
रुको!

2
00:00:01,280 --> 00:00:03,126
Bank teen din band rahega,
...
```

Transcription segments se:

```bash
hindi-captions segments.json -o captions.srt
# segments.json: [{"start": 0.0, "end": 4.2, "text": "..."}]
```

Video par caption jalana (ffmpeg, jo pehle se free hai):

```bash
ffmpeg -i video.mp4 -vf "subtitles=captions.srt" -c:a copy out.mp4
```

## Options

| Option | Matlab | Default |
|---|---|---|
| `-f, --format` | `srt` / `vtt` / `json` | `srt` |
| `--max-chars` | Ek screen par zyada se zyada characters | 32 |
| `--max-words` | Ek screen par zyada se zyada words | 7 |
| `--wpm` | Bolne ki speed, words per minute | 130 |
| `--segments` | Input ko JSON segments samjho | auto (`.json`) |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Sachhi baat / limitations

- Script mode mein timing **andaza** hai (bolne ki speed par), asli
  awaaz se sync nahi. Pakka sync chahiye to pehle awaaz ko
  faster-whisper se transcribe karke uska JSON is tool ko do.
- Ye tool video nahi banata, awaaz nahi banata — sirf captions.
- Roman Hindi aur Devanagari dono chalte hain; Hinglish mix bhi.

## License

MIT — free use karo, badlo, apne kaam mein lagao. Detail `LICENSE` mein.

## Madad / contribute

Bug mile ya naya feature chahiye to issue kholo. Hindi creators ke asli
use-case sabse zyada kaam ke hain — apni script ki misaal ke saath batao
kahan caption galat tuta.

## Speaker naam + English translation caption

Script mein bolne wale ka naam aur English translation ek hi line mein do,
caption mein Hindi upar aur English neeche aayega — Hindi aur bahar ke
dono darshak samjhenge:

```text
Ladhaad: रुको! Bank teen din band rahega. || Wait! The bank will stay closed for three days.
Kalu: Lekin UPI chalu rahega. || But UPI will keep working.
```

```bash
hindi-captions examples/bilingual-script.txt -o captions.srt
```

Screenshot jaisa output (video par caption aisa dikhega):

```text
┌─────────────────────────┐
│                         │
│      (video scene)      │
│                         │
│  Ladhaad: रुको! Bank    │
│  teen din band rahega.  │
│  Wait! The bank will    │
│  stay closed...         │
└─────────────────────────┘
```

Timing mein punctuation par chhota natural pause aur lambe shabdon ke liye
reading time apne aap judta hai. Badlav ki list `CHANGELOG.md` mein hai.
