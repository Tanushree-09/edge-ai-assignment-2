from board_link import Board

PORT = "COM4"

EXPECTED_SIZE = 4_608_000
EXPECTED_CRC = 801530388

b = Board(PORT, baud=921600)

print("\nChecking flash dataset...")

result = b.crc("flash")

print("\nFLASH CRC RESULT:")
print(result)

assert result["n"] == EXPECTED_SIZE, "Incorrect file size!"
assert result["crc"] == EXPECTED_CRC, "CRC mismatch!"

print("\nSUCCESS: All 144 clips are still present in flash.")
print("Size verified:", result["n"])
print("CRC verified:", result["crc"])