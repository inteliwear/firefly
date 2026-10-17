USBRecovery — serial and factory bootloader check
================================================
This sketch configures no GPIO. It can test another CH32X035 board with native
USB on PC16/PC17. A USB-to-UART bridge cannot test the native USB upload path.

Select FireFLY in Arduino and the 10 mm castellated PCB option (the default).
Select the MCU supply under Tools > MCU supply for USB:
- FireFLY / 5 V supply for the FireFLY board (about 4.7 V at the MCU).
- Other board / regulated 3.3 V for a test board with a 3.3 V regulator.
The setting describes MCU VDD, not the USB connector's 5 V VBUS.

FIRST FLASH
Use USB recovery mode. Put the test board into its factory BOOT mode using its
own BOOT/reset procedure, then upload. This replaces the application; it leaves
the factory loader in place. Confirm the target before flashing.

SERIAL MONITOR
Select the new FireFLY USB Serial port. Open at 115200 baud with Newline enabled.
The sketch prints a welcome message. Try:
  hello     -> echo: hello
  info      -> version and command list
  time      -> elapsed_us near 20000
  end       -> USB still available (and echo still works afterward)
  boot      -> enters the factory USB bootloader; serial port disappears
There is no unsolicited heartbeat so exact echo checks are possible.
A line of up to 159 ASCII bytes is accepted. Longer lines are rejected cleanly.

AUTOMATED SERIAL CHECK (does not flash or request a reset)
Install pyserial in a virtual environment, then run from the package root:
  python3 tools/check_usb.py --port /dev/cu.usbmodemYOURPORT
Windows: use a COM port. Close Serial Monitor before running this check.

USB RECOVERY ACCEPTANCE
1. Check BOOT recovery first by uploading this sketch through the ROM loader.
2. Run the serial check above.
3. Choose USB automatic and upload this sketch again with its CDC port selected.
   Arduino's 1200-baud open/close must make the ROM appear and flash successfully.
4. Run the serial check again, then repeat the automatic upload.
5. Upload EmptyUSB automatically, confirm CDC still enumerates, then upload
   USBRecovery automatically. Even an empty sketch must remain uploadable.
6. Disconnect power, reconnect, check serial, then repeat physical BOOT recovery.

Automatic reset requires USB task servicing. A sketch that hangs without yield()
or disables interrupts can still require physical BOOT recovery. The deliberately
shared USB development identity is for this in-house test, not shipped firmware.
