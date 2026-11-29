
/*
 * CRC-16 Configurable Streaming Accelerator
 * Supports CRC-16/CCITT-FALSE and CRC-16/BUYPASS
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

module tt_um_aneeshbankapur_crc16 (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,

    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,

    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);

    // ------------------------------------------------
    // 1. CRC STATE AND CONFIGURATION
    // ------------------------------------------------

    reg [15:0] crc_state;
    reg        poly_mode;

    wire [15:0] selected_poly;

    // 0 = CRC-16/CCITT-FALSE
    // 1 = CRC-16/BUYPASS

    assign selected_poly = poly_mode ?
                           16'h8005 :
                           16'h1021;


    // ------------------------------------------------
    // 2. BYTE-PARALLEL CRC DATAPATH
    // ------------------------------------------------

    function [15:0] crc16_byte;

        input [15:0] crc_in;
        input [7:0]  data_in;
        input [15:0] poly;

        reg [15:0] crc_work;
        reg feedback;
        integer i;

        begin

            crc_work = crc_in;

            // Process eight bits, MSB first
            for (i = 7; i >= 0; i = i - 1) begin

                feedback = crc_work[15] ^ data_in[i];

                crc_work = {crc_work[14:0], 1'b0};

                if (feedback)
                    crc_work = crc_work ^ poly;

            end

            crc16_byte = crc_work;

        end

    endfunction


    // ------------------------------------------------
    // 3. SEQUENTIAL CRC REGISTER
    // ------------------------------------------------

    always @(posedge clk) begin

        if (!rst_n) begin

            crc_state <= 16'hFFFF;
            poly_mode <= 1'b0;

        end

        else if (ena && uio_in[1]) begin

            // Initialize CRC and latch polynomial selection
            poly_mode <= uio_in[3];

            if (uio_in[3])
                crc_state <= 16'h0000;
            else
                crc_state <= 16'hFFFF;

        end

        else if (ena && uio_in[0]) begin

            // Process one complete byte per clock cycle
            crc_state <= crc16_byte(
                crc_state,
                ui_in,
                selected_poly
            );

        end

    end


    // ------------------------------------------------
    // 4. CRC OUTPUT SELECTION
    // ------------------------------------------------

    // READ_HIGH = 0: Lower CRC byte
    // READ_HIGH = 1: Upper CRC byte

    assign uo_out = uio_in[2] ?
                    crc_state[15:8] :
                    crc_state[7:0];


    // ------------------------------------------------
    // 5. BIDIRECTIONAL GPIO CONFIGURATION
    // ------------------------------------------------

    assign uio_out = 8'b00000000;
    assign uio_oe  = 8'b00000000;


    // Unused GPIO inputs
    wire _unused = &{uio_in[7:4], 1'b0};

endmodule

`default_nettype wire
