
## How it works

The CRC-16 Streaming Accelerator implements the CRC-16/CCITT-FALSE
error-detection algorithm in synchronous digital hardware.

The design accepts an 8-bit input byte through the DATA_IN bus.
Whenever DATA_VALID is asserted at the active clock edge, the
CRC datapath processes the input byte and updates its 16-bit
CRC state.

The CRC calculation uses the polynomial 0x1021, an initial
value of 0xFFFF, no input or output reflection, and a final
XOR value of 0x0000.

The INIT control reloads the CRC state to 0xFFFF.

The 16-bit CRC result is exposed through the 8-bit CRC_OUT bus.
READ_HIGH selects which byte is visible:

- READ_HIGH = 0: CRC[7:0]
- READ_HIGH = 1: CRC[15:8]

The design uses the standard Tiny Tapeout clock, reset and
enable interface.

## How to test

The design will be verified using a Verilog testbench.

The testbench will check:

1. Reset initializes the CRC state correctly.
2. INIT reloads the CRC initial value.
3. DATA_VALID controls when input bytes are accepted.
4. CRC updates correctly for consecutive input bytes.
5. READ_HIGH selects the correct CRC output byte.
6. Input data does not modify the CRC when DATA_VALID is low.

The CRC implementation will be compared against a software
reference model and standard CRC-16/CCITT-FALSE test vectors.

The standard test string "123456789" should produce 0x29B1.

## External hardware

No external hardware is required. The accelerator uses the
standard Tiny Tapeout digital input, output and control pins.
