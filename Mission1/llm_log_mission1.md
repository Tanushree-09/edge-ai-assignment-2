How many bytes per second can I send to an ESP32-S3 over USB?
Answer: it depends on which port.

Native USB port (ESP32-S3 built-in USB): it runs at USB Full Speed, 12 Mbit/s. The raw ceiling is about 1.5 MB/s, and a CDC bulk transfer in practice tops out around 0.5 to 1 MB/s. The baud rate you set means nothing here, because CDC is packets, not bits on a wire. The real limit comes from the 64-byte packets, the 1 ms USB frames, and how fast the board's firmware empties its receive buffer.
COM/UART port (through the bridge chip): the limit is baud ÷ 10, because each byte takes 10 bits on the wire (start, 8 data, stop). That gives 11,520 B/s at 115,200 baud, 92,160 B/s at 921,600 and 200,000 B/s at 2,000,000. The bridge chip may cap the rate below that.

Data rates of the audio itself (16 kHz):

Format	Predicted bytes/s
float32	64,000
int16	32,000
int8	16,000

COM/UART port (limit = baud ÷ 10, minus frame overhead):

Baud	Theoretical max	Predicted measured
115,200	11,520 B/s	about 11,000 B/s
921,600	92,160 B/s	about 88,000 B/s
2,000,000	200,000 B/s	about 190,000 B/s

The predicted measured values sit a few percent under the maximum. With 320 samples per packet at int16, each frame carries 640 payload bytes plus 13 bytes of header and CRC, so about 98% of the bytes are payload. That is where the small gap comes from.

Native USB port:

Predicted speed: about 500,000 B/s (0.5 MB/s).
Reason: USB Full Speed is 12 Mbit/s, but CDC bulk transfers use 64-byte packets and the board has to empty its buffer, so I expect well under the raw 1.5 MB/s.
Baud setting: I predict it has no effect on this port.

Real-time predictions (needs the rate in the first table):

COM at 115,200: cannot carry any 16 kHz format. Even int8 needs 16,000 B/s against 11,520 B/s available. It could carry 8 kHz int8 (8,000 B/s).
COM at 921,600 and 2,000,000: carry everything, including 16 kHz float32 (64,000 B/s).
USB: carries everything.

Packet size prediction:

8 samples per packet: slowest, because 13 bytes of overhead on 16 bytes of int16 payload means only about 55% of the bytes are audio.
64, 320 and 1,024: progressively closer to the raw link speed, with diminishing returns after 320.

Features coming back: 50 frames/s at hop = 20 ms, times 40 mels, times 4 bytes (float32) is 8,000 B/s, plus 13 bytes of overhead per frame, so about 8,650 B/s. Check whether the board sends float32. If it sends something else, adjust the number.