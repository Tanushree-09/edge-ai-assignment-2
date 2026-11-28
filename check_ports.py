"""
check_ports.py -- list every serial port and whether another program is using it.

    python check_ports.py

free  = nothing has it open, you can use it
BUSY  = another program has it open (Arduino Serial Monitor, a Python script still running...)
error = usually a Bluetooth port with nothing paired; ignore those
"""
import serial
import serial.tools.list_ports

for p in serial.tools.list_ports.comports():
    try:
        serial.Serial(p.device).close()
        status = "free"
    except serial.SerialException as e:
        status = "BUSY" if "denied" in str(e).lower() else "error"
    board = ""
    if "303A" in p.hwid.upper():
        board = "  <- board, native USB port"
    elif "CH34" in p.description.upper() or "CP210" in p.description.upper():
        board = "  <- board, COM (UART) port"
    print(f"{p.device:7s} {status:6s} {p.description}{board}")
