"""
build_report.py -- builds the Module 2 hand-in PDF for team 7 (SynaptiX).

    python report/build_report.py

Writes report/team_07_module2_report.pdf: commitment memo, mission records 1-5
(eight headings each), data card, LLM log and team reflection, Tools settings.

The ROLES table just below says who did each mission.
"""
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle, ListFlowable, ListItem)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "team_07_module2_report.pdf")

TEAM_NAME = "SynaptiX"
MEMBERS = ["Sharvani Mysoremath", "Simran S Patil", "Tanishi Jain", "Tanushree Tushar Samant"]

# ---- who did each mission ----
ROLES = {
    "Mission 1": "Tanushree Tushar Samant",
    "Mission 2": "Tanushree Tushar Samant",
    "Mission 3": "Tanishi Jain",
    "Mission 4": "Simran S Patil",
    "Mission 5": "Sharvani Mysoremath",
}

# ------------------------------------------------------------------ fonts and styles
FONTS = "C:/Windows/Fonts"
pdfmetrics.registerFont(TTFont("Body", f"{FONTS}/arial.ttf"))
pdfmetrics.registerFont(TTFont("Body-B", f"{FONTS}/arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Body-I", f"{FONTS}/ariali.ttf"))
pdfmetrics.registerFont(TTFont("Body-BI", f"{FONTS}/arialbi.ttf"))
pdfmetrics.registerFont(TTFont("Mono", f"{FONTS}/consola.ttf"))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-B", italic="Body-I", boldItalic="Body-BI")

INK = colors.HexColor("#1f2933")
ACCENT = colors.HexColor("#1d4e89")
MUTED = colors.HexColor("#52606d")
RULE = colors.HexColor("#cbd2d9")
HEAD_BG = colors.HexColor("#e4ecf5")
OK_BG = colors.HexColor("#e3f4e8")
BAD_BG = colors.HexColor("#fbe5e1")

ss = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("title", fontName="Body-B", fontSize=24, leading=29, textColor=ACCENT, spaceAfter=6),
    "subtitle": ParagraphStyle("subtitle", fontName="Body", fontSize=13, leading=17, textColor=MUTED),
    "h1": ParagraphStyle("h1", fontName="Body-B", fontSize=17, leading=21, textColor=ACCENT, spaceBefore=2,
                         spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Body-B", fontSize=11.5, leading=15, textColor=INK, spaceBefore=9,
                         spaceAfter=3),
    "body": ParagraphStyle("body", fontName="Body", fontSize=9.6, leading=13.4, textColor=INK, spaceAfter=4),
    "small": ParagraphStyle("small", fontName="Body", fontSize=8.4, leading=11, textColor=MUTED, spaceAfter=3),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=8.4, leading=10.6, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Body-B", fontSize=8.4, leading=10.6, textColor=INK),
    "caption": ParagraphStyle("caption", fontName="Body-I", fontSize=8.2, leading=10.5, textColor=MUTED,
                              alignment=TA_CENTER, spaceAfter=6),
    "memo": ParagraphStyle("memo", fontName="Body", fontSize=9.1, leading=12.2, textColor=INK, spaceAfter=3),
}
W = A4[0] - 36 * mm      # text width


def P(t, st="body"):
    return Paragraph(t, S[st])


def H1(t):
    return P(t, "h1")


def H2(t):
    return P(t, "h2")


def bullets(items, st="body"):
    return ListFlowable([ListItem(P(i, st), leftIndent=10, value="circle") for i in items], bulletType="bullet",
                        start="\u2022", leftIndent=12, bulletFontSize=8)


def table(rows, widths=None, header=True, highlight=None, font="cell"):
    data = [[c if not isinstance(c, str) else Paragraph(c, S["cellb" if (header and r == 0) else font])
             for c in row] for r, row in enumerate(rows)]
    if widths:
        widths = [w * W for w in widths]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [("GRID", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), HEAD_BG))
    for (r, colr) in (highlight or []):
        style.append(("BACKGROUND", (0, r), (-1, r), colr))
    t.setStyle(TableStyle(style))
    return t


def fig(path, width_frac, caption):
    p = os.path.join(ROOT, path)
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(p).getSize()
    w = W * width_frac
    return KeepTogether([Spacer(1, 3), Image(p, width=w, height=w * ih / iw), P(caption, "caption")])


def record(story, n, title, sections):
    story.append(H1(f"Mission {n}: {title}"))
    names = ["1. Aim", "2. Background", "3. Prediction", "4. Method", "5. Observations", "6. Analysis",
             "7. What we learnt", "8. LLM log"]
    for name, content in zip(names, sections):
        story.append(H2(name))
        for c in (content if isinstance(content, list) else [content]):
            story.append(P(c) if isinstance(c, str) else c)
    story.append(PageBreak())


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, f"Team 7 ({TEAM_NAME}) - AI255TBD Edge AI, Module 2 \"The Doorbell's Ears\"")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"page {doc.page}")
    canvas.restoreState()


story = []

# ================================================================== cover
story += [Spacer(1, 30 * mm), P("The Doorbell's Ears", "title"),
          P("AI255TBD Edge AI - Module 2: Sensor Data Acquisition on the Board", "subtitle"), Spacer(1, 6),
          P(f"Team 7 - {TEAM_NAME}", "subtitle"), P(", ".join(MEMBERS), "subtitle"), Spacer(1, 4),
          P("Board: ESP32-S3-DevKitC-1 N16R8 - submitted 30 November 2026", "subtitle"), Spacer(1, 14 * mm)]
story.append(table([
    ["Section", "What it contains"],
    ["Commitment memo", "One page for the client: the settings we would ship, with the numbers behind them"],
    ["Mission records 1-5", "Aim, Background, Prediction, Method, Observations, Analysis, What we learnt, LLM log"],
    ["Data card", "The labelled feature dataset team_07_dataset.npz (also data_card.md)"],
    ["LLM log and team reflection", "How we used an LLM in each mission, who did each mission, what we learnt as a team"],
    ["Appendix", "Arduino Tools settings, and where every file in the hand-in folder came from"],
], widths=[0.28, 0.72]))
story.append(Spacer(1, 10 * mm))
story.append(P("Headline results", "h2"))
story.append(table([
    ["", "Result"],
    ["Stream", "All 144 clips (2,304,000 samples, 7,200 packets) at real time over the COM port: 0 lost, "
               "0 damaged, 0 out of order"],
    ["Storage", "4,608,000-byte recording saved to flash in 36 s; CRC 2fc66214 matches after unplug/replug"],
    ["Features on the board", "0.70 ms per frame (budget 20 ms), down from 1.86 s with the starter code; "
                              "within 0.0002 dB of NumPy"],
    ["Dataset", "7,056 labelled frames, 1,176 per class; a lost packet can no longer shift any label"],
    ["Laptop vs board", "int16 / 16 kHz: 0.005 dB mean difference, classifier unchanged (0 of 48 predictions "
                        "change). 8 kHz without the filter: classifier falls to chance"],
], widths=[0.22, 0.78]))
story.append(PageBreak())

# ================================================================== commitment memo
story.append(H1("Commitment memo"))
memo = [
    "<b>To:</b> the doorbell client - <b>From:</b> Team 7 (SynaptiX) - <b>Date:</b> 30 November 2026 - "
    "<b>Re:</b> how the doorbell will take in, keep and describe sound",
    "We streamed all 144 clips into the board, kept the recording through a power cut, computed log-mel "
    "features on the board as the sound arrived, and compared them with a laptop. This is the design we commit to.",
]
for m in memo:
    story.append(P(m, "memo"))
story.append(table([
    ["Decision", "What we commit to", "Evidence"],
    ["Sampling", "<b>16 kHz</b>, with the microphone's anti-alias filter <b>on</b>",
     "Without the filter at 8 kHz, the 6,351 Hz regulator whine folds to 1,649 Hz (+29 to +36 dB in mel "
     "bands 24-26) and the classifier drops to chance (16.7 %)"],
    ["Format and scale", "<b>int16, S = 1.0</b> (32,000 B/s)",
     "SQNR 72-80 dB; board vs laptop 0.005 dB mean, 0.11 dB worst. int8 costs 8-19 points of accuracy"],
    ["Choosing S before hearing anything", "S = 1 is the ADC's own full scale, so nothing needs to be known in "
     "advance", "int16 leaves 96 dB of range: even silence clips keep 72 dB of SQNR, "
     "and the loudest sample we saw (0.75) leaves 2.5 dB of headroom. int8 would need S chosen in advance, "
     "trading the noise floor (S = 1) against clipping (S = 0.25 clips 2 % of word samples)"],
    ["Port and speed", "<b>COM (UART) port at 921,600 baud</b>, streamed in real time",
     "Carries 88,600 B/s with zero loss at every speed we tried: a <b>2.8x margin</b> over the 32,000 B/s needed "
     "(5.6x at 2,000,000 baud). The USB port is faster but drops packets above 5x real time"],
    ["Where the recording lives", "PSRAM (8 MB, OPI) while streaming, then <b>SAVE</b> to flash (FAT partition)",
     "4,608,000 bytes; SAVE takes 36 s. Flash file system 10,235,904 bytes, 5,627,904 left (55 %, about 175 s "
     "more audio). PSRAM keeps 3.6 MB spare. Tools: Flash 16 MB, Partition 3MB APP / 9.9MB FATFS, PSRAM OPI"],
    ["Features", "Log-mel, 30 ms window, 20 ms hop, 512-point FFT, 40 mel bands, 20 Hz - 8 kHz",
     "0.70 ms per frame (max 0.73 ms) against a 20 ms budget: <b>3.5 %</b>. 181 bytes per frame x 50 frames/s = "
     "<b>9,050 B/s</b> sent back"],
    ["What was lost", "<b>Nothing</b> in the full run",
     "7,200 of 7,200 packets, 0 sequence gaps, 0 bad CRC, 0 UART errors, 2,304,000 samples, 7,199 of 7,199 "
     "feature frames; every frame matches NumPy at the position the board reports. Tested by skipping packets "
     "10, 11 and 200: all three found exactly"],
    ["Laptop vs board", "The difference <b>does not matter</b> for this setting",
     "Mean 0.005 dB, worst 0.11 dB, all of it from int16 rounding (board arithmetic adds at most 0.0002 dB). "
     "A classifier trained on laptop features scores the same on board features: 66.7 %, 0 of 48 predictions "
     "change"],
], widths=[0.17, 0.30, 0.53]))
story.append(Spacer(1, 6))
story.append(P("<b>The one thing most likely to break this design:</b> the regulator whine at 6,351 Hz. It is "
               "louder than the room noise in every clip, silence included. It is harmless only because the "
               "anti-alias filter removes everything above 7.2 kHz and 16 kHz sampling keeps the whine where it "
               "is. If a cheaper microphone drops the filter, or someone lowers the sampling rate to save "
               "bandwidth, the whine lands in the speech band (1,649 Hz at 8 kHz) and our measurements show the "
               "classifier falling to chance. The second risk is the board's 32 KB receive buffer: it holds about "
               "one second of audio, so any stall longer than that (for example, saving to flash while "
               "streaming) loses data.", "memo"))
story.append(PageBreak())

# ================================================================== Mission 1
record(story, 1, "The pipe (data rate and data type)", [
    "Find out how many bytes per second each of the board's two ports can carry, whether that is enough for "
    "real-time audio in each format, and how packet size and the features coming back change the picture.",
    ["The board has two USB-C ports. <b>COM</b> goes through a USB-to-UART bridge chip (a CH343), so it is a "
     "real serial line: the baud rate is the number of bits per second on the wire, and each byte costs 10 bits "
     "(start, 8 data, stop). <b>USB</b> is the ESP32-S3's built-in USB (CDC class): data moves in 64-byte USB "
     "packets at Full Speed (12 Mbit/s), so a baud rate means nothing to it.",
     "Every frame we send carries 13 bytes of header and CRC on top of the samples."],
    [table([
        ["Quantity", "Prediction"],
        ["16 kHz audio", "float32 64,000 B/s; int16 32,000 B/s; int8 16,000 B/s (8 kHz: half of each)"],
        ["COM at 115,200 / 921,600 / 2,000,000 baud", "baud / 10 = 11,520 / 92,160 / 200,000 B/s, a little less "
                                                      "after the 13-byte frame overhead"],
        ["USB", "about 500,000 B/s (LLM estimate), independent of the baud setting"],
        ["Real time at 115,200 baud", "only 8 kHz int8 fits (8,000 of 11,520 B/s)"],
        ["Packet size (int16)", "payload share 16/29 = 55 % at 8 samples, 91 % at 64, 98 % at 320, 99 % at 1,024"],
        ["Features back", "40 floats x 4 B + 8 B + 13 B = 181 B per frame x 50 frames/s = 9,050 B/s"],
    ], widths=[0.38, 0.62])],
    ["mission1_final.py streamed 10 clips with <i>feat=False, store=\"none\"</i> at <i>speed=0</i> (as fast as "
     "possible), three runs per setting, on COM at 115,200, 921,600 and 2,000,000 baud and on USB. A run only "
     "counts as valid if the board received every sample with no sequence gaps and no bad CRCs. Speed is the "
     "board's sample count divided by wall-clock time. The real-time table used 5 s of audio at <i>speed=1</i> "
     "(valid and finished within 1.05 x the audio length). The packet-size sweep used 8, 64, 320 and 1,024 "
     "samples per packet."],
    [table([
        ["Port", "Theory (B/s)", "Measured (B/s)", "Efficiency"],
        ["COM 115,200", "11,520", "11,197", "97 %"],
        ["COM 921,600", "92,160", "85,743", "93 %"],
        ["COM 2,000,000", "200,000", "171,032", "86 %"],
        ["USB (best zero-loss, 48 samples per packet)", "-", "173,165", "-"],
        ["USB at baud 9,600 / 115,200 / 2,000,000 (32 per packet)", "-", "157,652 / 155,889 / 153,561", "-"],
    ], widths=[0.46, 0.16, 0.24, 0.14]),
     fig("Mission1/mission1_speed_vs_baud.png", 0.78, "Figure 1.1 - COM speed against baud (zero-loss runs), "
         "with the best zero-loss USB speed and the 16 kHz float32 requirement."),
     table([
         ["Real time at speed=1", "16k f32", "16k i16", "16k i8", "8k i16", "8k i8"],
         ["COM 115,200", "no (28.0 s)", "no (14.2 s)", "no (7.3 s)", "no (7.2 s)", "yes"],
         ["COM 921,600", "yes", "yes", "yes", "yes", "yes"],
         ["COM 2,000,000", "yes", "yes", "yes", "yes", "yes"],
         ["USB", "yes", "yes", "yes", "yes", "yes"],
     ], widths=[0.25, 0.15, 0.15, 0.15, 0.15, 0.15]),
     Spacer(1, 4),
     table([
         ["Samples per packet", "8", "64", "320", "1,024"],
         ["COM 2,000,000 (B/s)", "83,542", "124,326", "170,821", "185,431"],
         ["USB at speed=0", "76,272 (1 of 3 runs lost data)", "156,797", "lost data in 3 of 3", "lost data in 3 of 3"],
     ], widths=[0.25, 0.25, 0.15, 0.17, 0.18]),
     "Features coming back: 181 bytes per frame, the board always sends float32: 9,050 B/s at 50 frames/s. "
     "In the first features-on test only 8 of 149 frames came back, because the starter feature code took "
     "1.86 s per frame (see Mission 3)."],
    ["COM follows baud/10 closely: 97 % at 115,200, falling to 86 % at 2,000,000. The frame overhead only "
     "explains 2 %; the rest is time between packets (each <i>write()</i> call, the bridge chip's USB polling) "
     "which costs the same fixed time per packet, so it matters more as the wire gets faster. The packet-size "
     "sweep shows the same thing more strongly: at 8 samples per packet the COM port reached only 42 % of "
     "200,000 B/s, far below the 55 % payload share, because per-packet time dominates.",
     "USB ignores the baud setting (about 155,000 B/s at 9,600, 115,200 and 2,000,000), as expected for CDC. "
     "It was never near the predicted 500,000 B/s: the board reads incoming bytes one at a time while it also "
     "parses frames, and when the laptop sends as fast as it can, the board's 32 KB receive buffer overflows "
     "and packets are dropped (every <i>speed=0</i> run with 128 or more samples per packet lost data). So on "
     "USB the limit is how fast the board empties its buffer, not the cable.",
     "For the real-time table, the requirement is what matters: every port except COM at 115,200 baud carries "
     "every format at <i>speed=1</i>. At 115,200 baud only 8 kHz int8 fits, as predicted."],
    bullets(["A baud rate is a promise about the wire, not about the whole path: the COM port lost 3-14 % to "
             "per-packet gaps.",
             "USB has no baud rate; its real limit here was the board's receive loop, and it fails by dropping "
             "data rather than slowing down.",
             "Bigger packets are faster on COM, but on USB they made losses worse when sending flat out.",
             "The first run of anything is slower, so we repeated every measurement three times."]),
    ["<b>Question:</b> How many bytes per second can I send to an ESP32-S3 over USB? <b>LLM answer (summary):</b> "
     "native USB is Full Speed, 12 Mbit/s, so up to about 1.5 MB/s raw and 0.5-1 MB/s in practice for CDC; the "
     "baud setting is ignored. The COM port is limited to baud/10 (11,520 / 92,160 / 200,000 B/s).",
     "<b>What the board said:</b> the COM figures were right to within 3-14 %. The USB figure was wrong by about "
     "3x: the best zero-loss rate was 173,165 B/s, because the board's receive loop, not the USB link, is the "
     "limit. The claim that the baud setting is ignored on USB was correct."],
])

# ================================================================== Mission 2
record(story, 2, "What to send, and where to keep it", [
    "Choose the sampling rate, number format and scale; understand aliasing and quantisation noise; find where "
    "a full recording fits on the board; and make it survive a power cut.",
    ["<b>Aliasing:</b> a tone at f sampled at fs shows up at its distance from the nearest whole multiple of fs. "
     "Only a filter <i>before</i> sampling can remove it. <b>Quantisation:</b> q = clip(round(x/S x (2<super>b-1</super> - 1))). "
     "Each extra bit is worth about 6 dB of SQNR (signal-to-quantisation-noise ratio). <b>Memory:</b> our module is "
     "an N16R8: 16 MB flash and 8 MB PSRAM, and the PSRAM is octal (OPI), which must be selected in the Tools menu. "
     "The Arduino default assumes a 4 MB flash chip.",
     "Our team's room (from team_audio.py, team 7) has 100 Hz mains hum and a regulator whine, which we "
     "measured at 6,351 Hz."],
    [table([
        ["Quantity", "Prediction"],
        ["Whine at 8 kHz, no filter", "|6,351 - 8,000| = 1,649 Hz, in the middle of the speech band"],
        ["SQNR int16 / int8", "6.02 b + 1.76 = 98 / 50 dB for a full-scale sine. Our clips peak at 0.75 and "
         "average about -21 dBFS, so expect about 77 / 29 dB on words and less on silence"],
        ["Smaller S for int8", "better SQNR until the loudest samples clip, then much worse"],
        ["Longest SRAM recording", "largest free SRAM block about 233,000 B / 32,000 B/s = about 7 s"],
        ["PSRAM", "8 MB / 32,000 B/s = about 260 s, if the Tools menu enables OPI PSRAM"],
        ["All 144 clips at int16", "144 x 16,000 x 2 = 4,608,000 B: does not fit a 4 MB flash layout"],
    ], widths=[0.3, 0.7])],
    ["quant.py implements quantise / dequantise / pack / unpack exactly as the recipe. mission2_spectra_sqnr.py "
     "plots Hann-windowed spectra of silence clip 120 at 48 kHz, at 8 kHz without the filter and at 8 kHz with "
     "it, and measures SQNR for int16 and int8 (S = 1, 0.5, 0.25, 0.1) on all 144 clips. mission2_psram_test.py "
     "streamed growing recordings into PSRAM and read them back. For flash we finished <i>cmdSave()</i> in the "
     "sketch, chose the Tools settings that give a 9.9 MB file system, streamed all 144 clips (16 kHz, filter "
     "on, int16, S = 1), ran SAVE, unplugged and replugged the board, dumped the flash and compared it byte for "
     "byte (mission2_record_save.py)."],
    [fig("Mission2/mission2_figures/mission2_spectra_silence.png", 0.86, "Figure 2.1 - Silence clip: the whine "
         "at 6,351 Hz (48 kHz), its alias at 1,649 Hz (8 kHz, no filter), and the alias removed (8 kHz, filter on)."),
     table([
         ["SQNR (dB)", "word clip 0 ('on')", "silence clip 120", "mean over all words", "samples clipped (words)"],
         ["int16, S = 1", "80.0", "72.0", "76.7-78.7", "0 %"],
         ["int8, S = 1", "31.8", "23.7", "29.3-30.5", "0 %"],
         ["int8, S = 0.5", "34.6", "29.8", "31.0-31.9", "0.12-0.17 %"],
         ["int8, S = 0.25", "13.3", "35.8", "14.1-14.8", "1.7-2.4 %"],
     ], widths=[0.18, 0.2, 0.18, 0.22, 0.22]),
     Spacer(1, 4),
     table([
         ["Storage", "Result"],
         ["SRAM", "longest recording 7.25 s (largest free block 233,460 B)"],
         ["PSRAM", "refused (\"ERR no psram\") until Tools > PSRAM was set to OPI; then 250 s recorded and read back "
                   "exactly (8,257,524 B largest block, about 258 s)"],
         ["Flash", "with Flash Size 16 MB and Partition 3MB APP / 9.9MB FATFS: fs_total 10,235,904 B. SAVE wrote "
                   "4,608,000 B in 35.9 s"],
         ["After unplug and replug", "flash: 4,608,000 B, CRC 2fc66214 = CRC of what we sent, 0 samples differ. "
                                     "PSRAM: 0 bytes (lost)"],
     ], widths=[0.22, 0.78])],
    ["The alias appeared exactly where predicted and the filter removed it by 64.6 dB. It must come before "
     "sampling: once sampled, the alias at 1,649 Hz is an ordinary in-band frequency, and no later filter can "
     "tell it from real sound at 1,649 Hz.",
     "SQNR matched the prediction once the signal level is taken into account: the int16 step size sets noise at "
     "about -101 dBFS, so 80 dB means the word sits at about -21 dBFS. Silence is quieter, so its SQNR is lower. "
     "Halving S for int8 helps (more steps across the signal) until words clip; at S = 0.25 about 2 % of word "
     "samples clip and the error is dominated by clipping, while silence (peak 0.08) keeps improving.",
     "<b>Our choice: 16 kHz, filter on, int16, S = 1.</b> It keeps everything below 8 kHz, removes the whine, has "
     "80 dB of SQNR, never clips (peak 0.75), and at 32,000 B/s fits every port except COM at 115,200. int8 "
     "halves the bytes but costs about 47 dB of SQNR.",
     "The flash copy survived the power cut and PSRAM did not: PSRAM is volatile memory and flash is not. "
     "We used the FAT file system (FFat) instead of LittleFS because the 16 MB partition scheme with a large data "
     "area is the FAT one (3 MB app / 9.9 MB FATFS); it gives 10.2 MB, more than twice what we need."],
    bullets(["Aliasing is not noise: it puts a confident, wrong tone in the band, and only the analogue filter can "
             "stop it.",
             "SQNR depends on how loud the signal is, not just on the number of bits.",
             "\"N16R8\" is in the module's name for a reason: the PSRAM type and flash size must be told to the "
             "compiler.",
             "Read the error before changing code: \"ERR no psram\" was a Tools setting, not a bug."]),
    ["<b>Questions asked:</b> what \"N16R8\" and \"OPI\" mean for PSRAM; which partition schemes give a large data "
     "area on a 16 MB chip; how to write a large buffer to a file in chunks. <b>Answers:</b> N16R8 = 16 MB flash, "
     "8 MB octal PSRAM, so PSRAM must be set to OPI; the 3MB APP / 9.9MB FATFS scheme gives the largest data area. "
     "<b>Checked on the board:</b> PSRAM appeared (8,388,608 B) only with OPI; fs_total became 10,235,904 B.",
     "We also used an LLM coding assistant to write quant.py, the spectra/SQNR script and the record/SAVE/check "
     "script. We checked its quantiser against the board: it reproduces the CRC of the recording on flash exactly "
     "(this only matched after rounding in float32, as our original packing did; rounding in float64 changes a "
     "few half-way samples). Its SQNR numbers match the ones we measured first."],
])

# ================================================================== Mission 3
record(story, 3, "Features on the board", [
    "Compute log-mel features on the board as the sound arrives, check them against a NumPy version, make the "
    "board fast enough for real time, and find out whether the pipe or the compute is the bottleneck.",
    ["Recipe: frame (window 480, hop 320 at 16 kHz), Hann window, zero-pad to 512, power spectrum |X|<super>2</super>/512, "
     "40 HTK mel triangles from 20 Hz to 8 kHz, 10 log10(max(band, 1e-10)), optional DCT for MFCCs. A new frame "
     "arrives every hop: 320 / 16,000 = <b>20 ms</b>, so that is the compute budget per frame.",
     "The starter computes the spectrum with the DFT formula directly, calling cosf and sinf for every "
     "(frequency, sample) pair. A radix-2 FFT computes the same numbers in N/2 log2 N butterflies, and a "
     "\"twiddle table\" stores the cos/sin values once."],
    [table([
        ["Quantity", "Prediction"],
        ["Starter cost", "257 frequencies x 480 samples = 123,360 cosf and 123,360 sinf calls per frame: far over "
                         "20 ms on a 240 MHz chip"],
        ["FFT cost", "256 x 9 = 2,304 butterflies: well under 1 ms"],
        ["LLM estimate (logged)", "512-point float FFT: 0.1-0.3 ms with ESP-DSP, a few ms in plain C"],
        ["Board vs NumPy", "within 0.05 dB if both use the same quantised samples"],
        ["Bottleneck", "with a fast FFT, the pipe, not the compute"],
    ], widths=[0.3, 0.7])],
    ["features_np.py implements the recipe in NumPy. mission3_check.py compiles the board's features.h on the "
     "laptop (g++) and compares it with NumPy on the same quantised samples. mission3_board_timing.py streams "
     "clips with features on and reads compute_us and lag_s, and compares every board frame with NumPy. We "
     "measured the starter, rewrote features.h (twiddle table, iterative radix-2 FFT with bit-reversal, mel "
     "filters stored as only their non-zero weights), checked it on the laptop, flashed it and measured again: "
     "at speed 1 on USB and COM, a speed sweep with features off and on, and the 25 ms / 10 ms and 13-MFCC "
     "variants."],
    [fig("Mission3/mission3_figures/mission3_logmel_per_class.png", 0.92, "Figure 3.1 - Log-mel features of one "
         "clip per class. The whine is the bright band near 6.5 kHz, the hum is band 1; both are in every class."),
     table([
         ["16 kHz, win 480, hop 320, 40 mels", "Starter features.h", "Our features.h"],
         ["Time per frame on the board (mean / max)", "1,856,646 / 1,902,443 us", "700 / 741 us"],
         ["Share of the 20 ms budget", "9,283 %", "3.5 %"],
         ["lag_s at the end of the stream", "90 s and growing", "0.016 s, steady"],
         ["Worst |board - NumPy|, same samples", "0.0105 dB", "0.00012 dB"],
         ["Same code on the laptop", "6,284 us", "9 us"],
     ], widths=[0.4, 0.3, 0.3], highlight=[(2, OK_BG)]),
     Spacer(1, 4),
     table([
         ["Starter, real time", "COM 921,600 baud, 10 s", "USB, 1 s"],
         ["Packets lost", "447 of 500 (2,247 UART overflow errors, 3 damaged)", "0 of 50"],
         ["Feature frames back", "51 of 499", "49 of 49"],
         ["lag_s", "rises to 94 s", "rises to 90 s"],
     ], widths=[0.3, 0.42, 0.28]),
     Spacer(1, 4),
     table([
         ["Fastest zero-loss speed (fast features.h)", "Features off", "Features on", "What limits it"],
         ["COM 921,600", "2.8x (88,600 B/s)", "2.8x", "the baud rate; never lost data"],
         ["COM 2,000,000", "5.6x (180,000 B/s)", "5.6x", "the baud rate; never lost data"],
         ["USB", "7x (224,000 B/s)", "5x (160,000 B/s)", "the board's receive buffer overflows above this"],
     ], widths=[0.32, 0.2, 0.18, 0.3]),
     Spacer(1, 4),
     table([
         ["Variant, real time", "Time per frame", "Budget", "Share", "Bytes back per second"],
         ["30 ms / 20 ms, 40 log-mel", "700 us", "20 ms", "3.5 %", "181 x 50 = 9,050"],
         ["25 ms / 10 ms, 40 log-mel", "712 us", "10 ms", "7.1 %", "181 x 100 = 18,100"],
         ["30 ms / 20 ms, 13 MFCC", "731 us", "20 ms", "3.7 %", "73 x 50 = 3,650"],
         ["25 ms / 10 ms, 13 MFCC", "734 us", "10 ms", "7.3 %", "73 x 100 = 7,300"],
     ], widths=[0.3, 0.16, 0.12, 0.12, 0.3]),
     P("All variants: 0 frames lost and within 0.00013 of NumPy.", "small")],
    ["The starter was 93 times too slow. Most of its time goes into cosf/sinf with large arguments (up to about "
     "750 radians), which also costs accuracy: that is why it differs from NumPy by 0.01 dB while the FFT, which "
     "uses a table computed in double precision, differs by 0.0001 dB. The FFT does about 50 times fewer "
     "multiply-adds and no trigonometry per frame; the measured speed-up was about 2,650 times.",
     "Is the board keeping up? With the starter, no: lag_s grows by one frame time (1.86 s) per frame. On COM the "
     "laptop keeps sending at the baud rate while the board computes, so the 32 KB receive buffer fills in about "
     "one second and the rest is thrown away (447 of 500 packets). Our 1 s USB test lost nothing only because "
     "50 packets x 653 bytes = 32,650 bytes just fits that buffer. With the fast code both ports keep up with a "
     "steady 15-20 ms lag.",
     "Bottleneck: with features on, the compute uses 3.5 % of the budget, so it could run about 28 times real "
     "time. Data was lost long before that: on USB above 5x (above 7x with features off), and on COM the baud "
     "rate caps the speed. So <b>the pipe is the bottleneck</b>. Features lower USB's limit from 7x to 5x because "
     "the board's single loop spends time computing and sending frames back instead of reading.",
     "Halving the hop doubles the frames, so the compute share and the bytes sent back double. 13 MFCCs cost "
     "about 30 us more (the DCT) but cut the bytes back by 60 %. The 8 kHz version (Mission 5) takes 353 us: "
     "half the FFT size."],
    bullets(["Count the work before optimising: 246,720 trig calls per frame explained the whole problem.",
             "A faster algorithm can also be a more accurate one.",
             "Check the board against NumPy on the same quantised samples; otherwise quantisation hides maths errors.",
             "Once the compute was fast, the limit moved to the link and the receive buffer."]),
    ["<b>Before Mission 3 - question:</b> How long does a 512-point FFT take on an ESP32-S3? <b>LLM answer:</b> "
     "about 0.1-0.3 ms for a float FFT using Espressif's optimised ESP-DSP routine, and a few milliseconds for a "
     "plain C implementation. <b>What the board said:</b> our plain C radix-2 FFT, plus the window, mel filters "
     "and logs, takes 0.70 ms per frame in total, so \"a few milliseconds\" for plain C was too pessimistic.",
     "<b>Other questions:</b> what a twiddle-factor table and a radix-2 FFT are; why the starter is slow; how to "
     "store the mel filters sparsely. We used an LLM coding assistant to write features_np.py, the new "
     "features.h, the laptop test harness and the timing script. Every claim was tested: the new features.h was "
     "compared with NumPy on the laptop and on the board for all three feature settings, and its speed was "
     "measured on the board. One explanation it gave was wrong and we corrected it: it first said USB loses "
     "nothing because the laptop is made to wait; our own measurements show USB drops data when the receive "
     "buffer overflows."],
])

# ================================================================== Mission 4
record(story, 4, "Nothing lost", [
    "Stream all 144 clips in real time, account for every packet, sample and feature frame, make sure a lost "
    "packet cannot shift any label, and build a labelled dataset with a data card.",
    ["A <b>sequence number</b> on each packet shows that a packet is missing; a <b>CRC</b> shows that a packet is "
     "damaged. They catch different failures. The board reports, for each feature frame, the index of its first "
     "sample (first_sample), which is what lets us label frames.",
     "Clips are 16,000 samples long, which is exactly 50 hops, so the 50th window of every clip (samples "
     "15,680 to 16,159) runs into the next clip."],
    [table([
        ["Quantity", "Prediction"],
        ["Samples", "144 x 16,000 = 2,304,000"],
        ["Data packets", "2,304,000 / 320 = 7,200, plus 1 END frame, so frames_ok = 7,201"],
        ["Feature frames", "1 + (2,304,000 - 480) // 320 = 7,199"],
        ["Straddling frames", "one per clip boundary: 143. Clean frames: 144 x 49 = 7,056, 1,176 per class"],
        ["skip = (10, 11, 200)", "seq_gaps = 3, 960 samples missing, 5 frames overlap the hole (9, 10, 11, 199, "
                                 "200). With the starter sketch, every first_sample after packet 10 is 640 too "
                                 "small and after packet 200 960 too small"],
    ], widths=[0.25, 0.75])],
    ["mission4_stream_all.py streams all 144 clips with features on and the recording in PSRAM, checks every "
     "count against the prediction, looks for jumps in first_sample, and compares every board frame with NumPy "
     "at the position the board claims. We ran the skip test on the original sketch, fixed the sketch, ran it "
     "again, then did the full real-time run on the COM port and saved to flash. mission4_label.py labels the "
     "frames and writes the dataset."],
    [table([
        ["Full run, speed 1, COM 921,600", "Predicted", "Measured"],
        ["packets_sent / frames_ok", "7,200 / 7,201", "7,200 / 7,201"],
        ["seq_gaps, bad_crc, dup, uart_errors", "0, 0, 0, 0", "0, 0, 0, 0"],
        ["samples / stored bytes", "2,304,000 / 4,608,000", "2,304,000 / 4,608,000"],
        ["feature frames", "7,199", "7,199 (0 bad CRC on the way back)"],
        ["frames at the wrong position", "0", "0"],
        ["SAVE: flash CRC", "2fc66214", "2fc66214 (36.2 s)"],
    ], widths=[0.4, 0.28, 0.32], highlight=[(i, OK_BG) for i in range(1, 7)]),
     Spacer(1, 4),
     table([
         ["skip = (10, 11, 200)", "Original sketch", "Fixed sketch"],
         ["seq_gaps", "3", "3"],
         ["samples counted by the board", "2,303,040", "2,304,000 (960 zero-filled)"],
         ["feature frames received", "7,196", "7,194"],
         ["jumps in first_sample", "none", "2: packets [10, 11] and [200] located exactly"],
         ["frames at the wrong position", "<b>7,187 of 7,196</b>", "<b>0 of 7,194</b>"],
     ], widths=[0.34, 0.3, 0.36], highlight=[(5, BAD_BG)]),
     Spacer(1, 4),
     table([
         ["Dataset team_07_dataset.npz", ""],
         ["Kept frames", "7,056 = 144 clips x 49 frames; 1,176 per class"],
         ["Dropped", "143 frames that straddle two clips"],
         ["Per frame", "40 log-mel values (from the board), label, label_id, clip_id, first_sample, frame_in_clip"],
     ], widths=[0.3, 0.7])],
    ["The accounting matched the prediction in every count, and the board's features sit exactly where it says "
     "they do. The skip test showed why that check matters: the original sketch counted only samples that "
     "arrived, so after a lost packet every first_sample was too small. 7,187 of 7,196 frames claimed the wrong "
     "audio, and labelling them would have put the wrong word on most of the dataset, silently.",
     "<b>Our fix</b> (bridgeGap() in the sketch): when packets are missing, the board adds the missing samples to "
     "its count, writes zeros for them into the store, throws away the half-filled window and restarts on the "
     "next hop boundary. After that, first_sample jumps over the hole, the hole gives back the exact packet "
     "numbers, no frame mixes audio from both sides, and frame k still starts at k x 320. Labels are taken only "
     "from first_sample (clip = first_sample // 16,000), never from counting frames.",
     "Straddling frames: we drop them. Each is two-thirds one clip and one-third the next, so neither label is "
     "honest, and dropping 2 % of frames costs little.",
     "Fastest zero-loss setting on each port: see Mission 3 - COM is capped by its baud rate and never lost data "
     "(2.8x at 921,600, 5.6x at 2,000,000); USB loses packets above 5x with features on."],
    bullets(["Loss you can count is not the same as loss you can place: the board counted 3 gaps but still shifted "
             "every later label.",
             "The fix belongs where the samples are counted, on the board, not in the labelling script.",
             "A prediction written down before the run turns \"looks fine\" into a check that can fail.",
             "Clip-level labels on 1 s clips mean many \"word\" frames are only background; the data card says so."]),
    ["<b>Questions asked:</b> how to tell which packets are missing using only what the board sends back; how to "
     "keep frame positions aligned after a gap; how to handle frames that straddle two clips. We used an LLM "
     "coding assistant to write the stream/accounting script, the bridgeGap() change in the sketch and the "
     "labelling script. <b>Checked on the board:</b> the skip test before and after the fix (7,187 wrong "
     "positions before, 0 after, packets located exactly) and the full run."],
])

# ================================================================== Mission 5
record(story, 5, "Laptop vs board (domain shift)", [
    "Measure how different the board's features are from a laptop's, find out where the difference comes from, "
    "and whether it matters for a classifier, for several stream settings, then choose the one to ship.",
    ["A model trained on laptop features will see board features in the field. Any systematic difference is a "
     "domain shift. Possible causes are what we send (quantisation, clipping, aliasing) and how the board computes "
     "(float32 arithmetic). Comparing three versions of every frame separates them: B = board, L = laptop on the "
     "original float32 clip with the filter on, Q = NumPy on exactly the quantised samples the board received. "
     "B - L is the total, Q - L is the part caused by what we send, B - Q is the board's own arithmetic."],
    [table([
        ["Setting", "Prediction"],
        ["int16, S = 1, 16 kHz", "tiny difference; the classifier does not notice"],
        ["int8, S = 1", "quantisation noise raises the quietest bands by a few dB; silence worst"],
        ["int8, smaller S", "lower noise floor, but loud words clip and spread energy into other bands"],
        ["8 kHz, no filter", "the whine aliases to 1,649 Hz: tens of dB in a few mid bands; classifier badly hurt"],
        ["B - Q", "about 0.0001 dB in every setting (from Mission 3)"],
    ], widths=[0.25, 0.75])],
    ["mission5_board_runs.py streamed all 144 clips to the board for four more settings (int8 with S = 1, 0.5 and "
     "0.25 at 16 kHz with the filter; int16 at 8 kHz without the filter, window 240, hop 160, FFT 256), at "
     "speed 2 on the COM port; all four runs were clean. The int16 / 16 kHz run is the Mission 4 run. "
     "mission5_analysis.py drops straddling frames, compares B, L and Q frame by frame, and draws heat maps. The "
     "classifier is nearest centroid on per-clip vectors (mean and standard deviation of each band, 80 numbers), "
     "standardised with the training set, trained on laptop features of 16 clips per class and tested on the "
     "other 8 per class (48 clips), first with laptop and then with board features."],
    [table([
        ["Setting", "B - L mean", "B - L worst", "Q - L mean", "B - Q worst", "Test on laptop", "Test on board",
         "Predictions changed"],
        ["int16, S = 1, 16 kHz", "0.005", "0.11", "0.005", "0.0002", "66.7 %", "66.7 %", "0 of 48"],
        ["int8, S = 1", "1.56", "17.8", "1.56", "0.0001", "66.7 %", "50.0 %", "23"],
        ["int8, S = 0.5", "0.82", "27.9", "0.82", "0.0001", "66.7 %", "58.3 %", "10"],
        ["int8, S = 0.25", "1.15", "35.3", "1.15", "0.0001", "66.7 %", "47.9 %", "24"],
        ["8 kHz, no filter", "7.96", "50.2", "7.96", "0.0001", "58.3 %", "16.7 %", "38"],
    ], widths=[0.19, 0.1, 0.1, 0.1, 0.1, 0.13, 0.13, 0.15], highlight=[(1, OK_BG), (5, BAD_BG)]),
     P("Differences in dB. Chance accuracy is 16.7 %. Per-band numbers: mission5_per_band.csv; per class: "
       "mission5_results.txt.", "small"),
     table([
         ["Mean |B - L| per class (dB)", "on", "off", "stop", "go", "_unknown", "_silence"],
         ["int16, S = 1", "0.00", "0.01", "0.00", "0.00", "0.00", "0.01"],
         ["int8, S = 1", "1.52", "1.58", "1.46", "1.48", "1.36", "1.92"],
         ["int8, S = 0.5", "0.84", "0.85", "0.78", "0.84", "0.74", "0.90"],
         ["int8, S = 0.25", "1.32", "1.20", "1.15", "1.44", "1.38", "0.43"],
         ["8 kHz, no filter", "7.63", "7.97", "8.00", "7.46", "7.27", "9.45"],
     ], widths=[0.28, 0.12, 0.12, 0.12, 0.12, 0.12, 0.12]),
     fig("Mission5/mission5_figures/mission5_heatmap_class_band.png", 0.78, "Figure 5.1 - Mean board - laptop "
         "difference per class and mel band, for each setting."),
     fig("Mission5/mission5_figures/mission5_heatmap_time_band.png", 0.98, "Figure 5.2 - Board - laptop "
         "difference over time for one word clip and one silence clip (clipped to +-20 dB).")],
    ["<b>Cause separation:</b> B - Q is at most 0.0002 dB in every setting, so the board's arithmetic contributes "
     "nothing that matters. All of the difference comes from what we send.",
     "<b>int16:</b> 0.005 dB on average, worst 0.11 dB in the quietest frames; no prediction changes.",
     "<b>int8, S = 1:</b> int8's step size puts the quantisation noise about 53 dB below full scale, which is "
     "above the quietest bands, and lifts them by about 1.7 dB in bands 3-35, most in silence. The loud whine bands (36-37) are "
     "unchanged; the top band, almost empty after the filter, is off by 8.8 dB. The board-side classifier loses "
     "17 points: \"on\", \"off\" and \"go\" collapse into \"stop\" and \"_unknown\".",
     "<b>Smaller S:</b> S = 0.5 halves the noise floor (0.82 dB mean) but short loud bursts clip (worst 27.9 dB); it "
     "is the best int8 setting (58.3 %). At S = 0.25 clipping spreads energy into the mid and high bands during "
     "words (up to 2.2 dB on average in bands 17-22, worst 35 dB) while silence gets cleaner (0.43 dB) - exactly the trade-off predicted in Mission 2.",
     "<b>8 kHz without the filter:</b> the whine lands in bands 24-26 at +29 to +36 dB, and noise from above 4 kHz "
     "folds back and lifts every band by about 6 dB. Every word is classified \"_unknown\" and every silence "
     "\"go\": chance level.",
     "With 48 test clips each clip is about 2 points, so small differences between the int8 settings are not "
     "reliable; the large ones are. 66.7 % is the limit of this simple classifier, not of the data.",
     "<b>Our choice:</b> int16, S = 1, 16 kHz, filter on. It is the only setting where the board's features can be "
     "used as if they came from the laptop. int8 would halve bandwidth and storage, but both are already well "
     "within budget (2.8x margin on COM, 55 % of flash free), so there is nothing to gain."],
    bullets(["Domain shift here comes from the data path, not from the chip's maths.",
             "A few dB in the quietest bands is enough to move a nearest-centroid classifier.",
             "Clipping and a raised noise floor hurt different classes: choose S knowing which you care about.",
             "The anti-alias filter is not optional; without it the doorbell hears its own power supply."]),
    ["<b>Questions asked:</b> how to separate quantisation effects from board arithmetic; how nearest centroid "
     "with standardisation works; why the 8 kHz board features fool the classifier. We used an LLM coding "
     "assistant to write the board-run and analysis scripts. <b>Checked:</b> the alias position (1,649 Hz) and the "
     "noise-floor effect match the Mission 2 measurements, and B - Q matches the Mission 3 check."],
])

# ================================================================== data card
story.append(H1("Data card: team_07_dataset.npz"))
story += [
    H2("Source"),
    P("144 one-second clips from team_audio.py for team 7: 24 each of on, off, stop, go, _unknown (other words) and "
      "_silence. Words are speech-synthesiser recordings (many voices and accents) placed at a random time, level "
      "(0.35-0.7) and speed (plus or minus 7 %). Every clip, silence included, contains our room: noise, 100 Hz "
      "mains hum and the regulator whine at 6,351 Hz."),
    H2("How it was made"),
    table([
        ["Setting", "Value"],
        ["Sampling", "16 kHz, anti-alias filter on"],
        ["Format sent", "int16, S = 1.0"],
        ["Link", "COM (UART) port, 921,600 baud, speed 1 (real time), 320 samples per packet"],
        ["Features", "Log-mel computed on the board: window 480 (30 ms), hop 320 (20 ms), FFT 512, Hann, 40 HTK mel "
                     "bands 20 Hz - 8 kHz, 10 log10(max(band, 1e-10))"],
        ["Board compute", "700 us per frame on average (max 726 us), 3.5 % of the 20 ms budget"],
        ["Recording", "4,608,000 bytes in PSRAM, then SAVE to flash, CRC 2fc66214"],
    ], widths=[0.22, 0.78]),
    H2("Contents"),
    P("7,056 frames x 40 features (float32, dB), each with label, label_id, clip_id (0-143), first_sample and "
      "frame_in_clip (0-48). <b>1,176 frames per class</b> (24 clips x 49 frames). The 143 frames that straddle two "
      "clips were dropped (listed in dropped_first_sample)."),
    H2("What was lost, and how we know"),
    P("Nothing. 7,200 of 7,200 packets (frames_ok 7,201 with END); 0 sequence gaps, bad CRCs, duplicates and UART "
      "errors; 2,304,000 samples; 7,199 of 7,199 feature frames, 0 damaged on the way back. first_sample steps by "
      "exactly 320 on every frame, and every frame matches NumPy at the position the board reports (worst "
      "0.00012 dB). The flash copy's CRC matches what was sent; the identical earlier recording passed an "
      "unplug/replug check. The accounting itself was tested by skipping packets 10, 11 and 200: all three were "
      "located from jumps in first_sample. Labels come only from first_sample, so a lost packet cannot shift them."),
    H2("Known problems"),
    bullets(["Labels are per clip, not per frame: a word fills only part of its clip, so many frames labelled with a "
             "word contain only background.",
             "The hum and whine are in every class at the same level; a model could latch onto small differences "
             "in them.",
             "Neighbouring frames overlap by 160 samples and are strongly correlated: split train and test by "
             "clip_id, never by frame.",
             "Small and synthetic: 24 clips per class, synthetic voices, one simulated room, no real microphone, "
             "distance or reverberation.",
             "int16 quantisation sets a noise floor (SQNR about 72 dB on silence, 77-80 dB on words)."]),
    H2("Do not use this data for"),
    bullets(["claiming accuracy on real doorbell audio, other rooms or real microphones;",
             "speaker or accent recognition (voices are synthetic and their identities are not recorded);",
             "finding when a word starts or stops;",
             "comparing with other teams' data (each team's room and speakers differ);",
             "evaluation with a random frame-level split."]),
    PageBreak(),
]

# ================================================================== LLM log + reflection
story.append(H1("LLM log and team reflection"))
story.append(H2("How we used an LLM"))
story.append(table([
    ["Mission", "What we asked or had it do", "How we checked it (the board is the judge)"],
    ["Before 1", "Bytes per second to an ESP32-S3 over USB", "COM estimate right to 3-14 %; USB estimate 3x too high "
                                                            "(measured 173,165 B/s best zero-loss)"],
    ["2", "Meaning of N16R8 and OPI; partition schemes; code for quantise/pack/unpack, SQNR and spectra, and the "
          "record/SAVE/check script", "PSRAM appeared only with OPI; quantiser reproduces the flash CRC exactly; "
                                     "power-cut check passed with 0 samples different"],
    ["Before 3", "How long a 512-point FFT takes on an ESP32-S3", "Said 0.1-0.3 ms (ESP-DSP) or a few ms (plain C); "
                                                                  "our plain C frame takes 0.70 ms in total"],
    ["3", "Why the starter is slow; twiddle tables and radix-2 FFT; code for the NumPy pipeline, the fast "
          "features.h, a laptop test harness and the timing script", "Compared with NumPy on the laptop and the "
          "board (worst 0.00013); speed measured on the board. One wrong explanation (USB flow control) corrected "
          "from our own data"],
    ["4", "Locating lost packets; keeping frames aligned after a gap; code for accounting, the sketch fix and "
          "labelling", "Skip test before and after the fix; full run matched every predicted count"],
    ["5", "Cause separation, nearest centroid; code for the board runs and the analysis", "Alias and noise-floor "
          "effects match Mission 2; B - Q matches Mission 3"],
], widths=[0.1, 0.45, 0.45]))
story.append(P("An LLM coding assistant wrote a large part of the code for Missions 2 to 5. We are declaring that "
               "here as the rules ask. Every number in this report was measured on our board, not taken from the "
               "LLM, and each of us is responsible for being able to explain every line of the code at the live "
               "check.", "body"))
story.append(H2("Who did each mission"))
story.append(table([["Mission", "Done by"]] + [[m, who] for m, who in ROLES.items()], widths=[0.25, 0.75]))
story.append(H2("Team reflection"))
story += [
    P("<b>What went well.</b> Writing a number down before each run made the report easy to check: the predicted "
      "7,200 packets and 7,199 frames either matched or they did not. Comparing the board with NumPy on the same "
      "quantised samples caught every maths question in seconds, and the skip test found a real bug that would "
      "have mislabelled almost the whole dataset."),
    P("<b>What was hard.</b> The hardware set-up took longer than the code: finding the right port (one of our "
      "laptops listed eight Bluetooth serial ports before the board), the PSRAM and partition settings, and a second "
      "cable the laptop would not detect, which held up our COM-port tests. Cable swaps mid-stream look exactly like crashes, so we learned to check "
      "the port list before suspecting the code."),
    P("<b>What we would do differently.</b> Run the skip test in Mission 1, not Mission 4: it is cheap and it shows "
      "whether the counts can be trusted. And save every raw board run from the very first mission, as we did from "
      "Mission 3 on: it let us redo all of Mission 5's analysis without the board."),
    PageBreak(),
]

# ================================================================== appendix
story.append(H1("Appendix: Tools settings and files"))
story.append(H2("Arduino IDE, Tools menu (esp32 by Espressif 3.3.8)"))
story.append(table([
    ["Setting", "Value", "Why"],
    ["Board", "ESP32S3 Dev Module", "our module is an ESP32-S3-DevKitC-1 N16R8"],
    ["USB CDC On Boot", "Enabled", "the sketch listens on the native USB port as well as COM"],
    ["Flash Size", "16MB (128Mb)", "N16 = 16 MB flash; the default assumes 4 MB"],
    ["Partition Scheme", "16M Flash (3MB APP/9.9MB FATFS)", "gives a 10,235,904-byte file system for SAVE"],
    ["PSRAM", "OPI PSRAM", "R8 = 8 MB octal PSRAM; anything else gives \"ERR no psram\""],
    ["Everything else", "default", "CPU 240 MHz, USB Mode Hardware CDC and JTAG"],
], widths=[0.2, 0.33, 0.47]))
story.append(P("Command-line equivalent: arduino-cli compile -b "
               "esp32:esp32:esp32s3:CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi", "small"))
story.append(H2("Files in the hand-in folder"))
story.append(table([
    ["Path", "What it is"],
    ["team_07_module2_report.pdf", "This report"],
    ["team_07_dataset.npz", "The labelled feature dataset (with team_07_dataset_summary.txt)"],
    ["data_card.md", "The data card (also in this PDF)"],
    ["sketch/doorbell_board_starter/", "Finished sketch: SAVE to flash (FFat), lost-packet fix (bridgeGap), fast "
                                       "features.h; sketch/tools_settings.txt"],
    ["project/", "All our Python code with its results, in the layout it runs in: board_link.py (adds wait=), "
                 "quant.py, features_np.py, check_ports.py, Mission1 to Mission5 (scripts, raw board runs, CSV and "
                 "text results, figures) and report/build_report.py. Add speech_pool.npz from the handout to rerun"],
], widths=[0.32, 0.68]))

doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                        bottomMargin=17 * mm, title="Team 7 Module 2 - The Doorbell's Ears", author=f"Team 7 {TEAM_NAME}")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("wrote", OUT)
