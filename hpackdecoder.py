from bitarray import bitarray
import re
from collections import deque


class hpackdecoder:

    huffman_dict = {
        "0": bitarray("00000"),
        "1": bitarray("00001"),
        "2": bitarray("00010"),
        "3": bitarray("011001"),
        "4": bitarray("011010"),
        "5": bitarray("011011"),
        "6": bitarray("011100"),
        "7": bitarray("011101"),
        "8": bitarray("011110"),
        "9": bitarray("011111"),
        ":": bitarray("1011100"),
        ".": bitarray("010111"),
        "A": bitarray("100001"),
        "B": bitarray("1011101"),
        "C": bitarray("1011110"),
        "D": bitarray("1011111"),
        "E": bitarray("1100000"),
        "F": bitarray("1100001"),
        "G": bitarray("1100010"),
        "H": bitarray("1100011"),
        "I": bitarray("1100100"),
        "J": bitarray("1100101"),
        "K": bitarray("1100110"),
        "L": bitarray("1100111"),
        "M": bitarray("1101000"),
        "N": bitarray("1101001"),
        "O": bitarray("1101010"),
        "P": bitarray("1101011"),
        "Q": bitarray("1101100"),
        "R": bitarray("1101101"),
        "S": bitarray("1101110"),
        "T": bitarray("1101111"),
        "U": bitarray("1110000"),
        "V": bitarray("1110001"),
        "W": bitarray("1110010"),
        "X": bitarray("11111100"),
        "Y": bitarray("1110011"),
        "Z": bitarray("11111101"),
        "[": bitarray("11111111") + bitarray("11011"),
        "\\": bitarray("11111111") + bitarray("11111110") + bitarray("000"),
        "]": bitarray("11111111") + bitarray("11100"),
        "^": bitarray("11111111") + bitarray("111100"),
        "_": bitarray("100010"),
        "a": bitarray("00011"),
        "b": bitarray("100011"),
        "c": bitarray("00100"),
        "d": bitarray("100100"),
        "e": bitarray("00101"),
        "f": bitarray("100101"),
        "g": bitarray("100110"),
        "h": bitarray("100111"),
        "i": bitarray("00110"),
        "j": bitarray("1110100"),
        "k": bitarray("1110101"),
        "l": bitarray("101000"),
        "m": bitarray("101001"),
        "n": bitarray("101010"),
        "o": bitarray("00111"),
        "p": bitarray("101011"),
        "q": bitarray("1110110"),
        "r": bitarray("101100"),
        "s": bitarray("01000"),
        "t": bitarray("01001"),
        "u": bitarray("101101"),
        "v": bitarray("1110111"),
        "w": bitarray("1111000"),
        "x": bitarray("1111001"),
        "y": bitarray("1111010"),
        "z": bitarray("1111011"),
        "-": bitarray("010110"),
        " ": bitarray("010100"),
        "!": bitarray("11111110") + bitarray("00"),
        '"': bitarray("11111110") + bitarray("01"),
        "#": bitarray("11111111") + bitarray("1010"),
        "$": bitarray("11111111") + bitarray("11001"),
        "%": bitarray("010101"),
        "&": bitarray("11111000"),
        "'": bitarray("11111111") + bitarray("010"),
        "(": bitarray("11111110") + bitarray("10"),
        ")": bitarray("11111110") + bitarray("11"),
        "*": bitarray("11111001"),
        "+": bitarray("11111111") + bitarray("011"),
        ",": bitarray("11111010"),
        "/": bitarray("011000"),
        ";": bitarray("11111011"),
        "<": bitarray("11111111") + bitarray("1111100"),
        "=": bitarray("100000"),
        ">": bitarray("11111111") + bitarray("1011"),
        "?": bitarray("11111111") + bitarray("00"),
        "@": bitarray("11111111") + bitarray("11010"),
    }

    hpack_static_table = [
        (":authority", ""),
        (":method", "GET"),
        (":method", "POST"),
        (":path", "/"),
        (":path", "/index.html"),
        (":scheme", "http"),
        (":scheme", "https"),
        (":status", "200"),
        (":status", "204"),
        (":status", "206"),
        (":status", "304"),
        (":status", "400"),
        (":status", "404"),
        (":status", "500"),
        ("accept-charset", ""),
        ("accept-encoding", "gzip, deflate"),
        ("accept-language", ""),
        ("accept-ranges", ""),
        ("accept", ""),
        ("access-control-allow-origin", ""),
        ("age", ""),
        ("allow", ""),
        ("authorization", ""),
        ("cache-control", ""),
        ("content-disposition", ""),
        ("content-encoding", ""),
        ("content-language", ""),
        ("content-length", ""),
        ("content-location", ""),
        ("content-range", ""),
        ("content-type", ""),
        ("cookie", ""),
        ("date", ""),
        ("etag", ""),
        ("expect", ""),
        ("expires", ""),
        ("from", ""),
        ("host", ""),
        ("if-match", ""),
        ("if-modified-since", ""),
        ("if-none-match", ""),
        ("if-range", ""),
        ("if-unmodified-since", ""),
        ("last-modified", ""),
        ("link", ""),
        ("location", ""),
        ("max-forwards", ""),
        ("proxy-authenticate", ""),
        ("proxy-authorization", ""),
        ("range", ""),
        ("referer", ""),
        ("refresh", ""),
        ("retry-after", ""),
        ("server", ""),
        ("set-cookie", ""),
        ("strict-transport-security", ""),
        ("transfer-encoding", ""),
        ("user-agent", ""),
        ("vary", ""),
        ("via", ""),
        ("www-authenticate", ""),
    ]

    class DynamicTable:
        def __init__(self, max_size=4096):
            self.table = deque()
            self.max_size = max_size

        def get_table(self):
            return list(self.table)

        def add_entry(self, name, value):
            entry = (name, value)
            entry_size = len(name) + len(value) + 32

            while entry_size > self.max_size and len(self.table) > 0:
                evicted_entry = self.table.popleft()
                evicted_size = len(evicted_entry[0]) + len(evicted_entry[1]) + 32
                self.max_size += evicted_size

            self.table.append(entry)

    def decode_huffman(self, huffman_encoded):
        decoded_string = ""
        bitstream = bitarray()
        bitstream.frombytes(huffman_encoded)
        print(f"number of bits {len(bitstream)}")
        position = 0

        try:
            decoded_string = "".join(bitstream.decode(self.huffman_dict))
        except ValueError as e:
            match = re.search(r"at position (\d+)", str(e))
            if match:
                position = int(match.group(1))
            decoded_string = "".join(
                bitstream[:position].decode(self.huffman_dict)
            )
            return decoded_string

        return decoded_string

    def get_bits_from_bytes(self, byte_data):
        bits = []
        for byte in byte_data:
            for i in range(8):
                bits.append((byte >> (7 - i)) & 1)
        return bits

    def get_prefix(self, encoded_block, prefix_size=3):
        mask = (1 << prefix_size) - 1
        first_byte = encoded_block[0]
        return first_byte & mask

    def decode_integer_hpack(self, payload, start_index=0):
        byte = payload[start_index]
        if byte & 0x80 == 0:
            return byte, 1
        value = byte & 0x7F
        length = 1
        while payload[start_index + length] & 0x80 != 0:
            value = (value << 7) | (payload[start_index + length] & 0x7F)
            length += 1
        value = (value << 7) | (payload[start_index + length - 1] & 0x7F)
        return value, length

    def decode_string_literal_hpack(self, payload, start_index, length):
        return payload[start_index:start_index + length].decode(
            "utf-8", errors="ignore"
        )

    def decode_hpack(self, payload):
        headers = []
        i = 0
        try:
            while i < len(payload):
                byte = payload[i]

                if byte & 0x80:
                    index = byte & 0x7F
                    if 1 <= index <= len(self.hpack_static_table):
                        headers.append(self.hpack_static_table[index - 1])
                    i += 1

                elif byte & 0x40:
                    index = byte & 0x3F
                    if 1 <= index <= len(self.hpack_static_table):
                        name = self.hpack_static_table[index - 1][0]
                        value_length = payload[i + 1] & 0x7F

                        if payload[i + 1] & 0x7F:
                            value = self.decode_huffman(
                                payload[i + 2:i + 2 + value_length]
                            )
                        else:
                            value = self.decode_string_literal_hpack(
                                payload, i + 2, value_length
                            )

                        headers.append((name, value))
                        i += 2 + value_length
                    else:
                        name_length = payload[i + 1] & 0x7F
                        if payload[i + 1] & 0x80:
                            name = self.decode_huffman(
                                payload[i + 2:i + 2 + name_length]
                            )
                        else:
                            name = self.decode_string_literal_hpack(
                                payload, i + 2, name_length
                            )

                        i += 2 + name_length
                        value_length = payload[i] & 0x7F

                        if payload[i] & 0x7F:
                            value = self.decode_huffman(
                                payload[i + 1:i + 1 + value_length]
                            )
                        else:
                            value = self.decode_string_literal_hpack(
                                payload, i + 1, value_length
                            )

                        i += 1 + value_length
                        headers.append((name, value))

                elif (byte & 0xF0) == 0 or (byte & 0x10):
                    index = byte & 0x0F
                    if 1 <= index <= len(self.hpack_static_table):
                        name = self.hpack_static_table[index - 1][0]
                        value_length = payload[i + 1] & 0x7F

                        if payload[i + 1] & 0x80:
                            value = self.decode_huffman(
                                payload[i + 2:i + 2 + value_length]
                            )
                        else:
                            value = self.decode_string_literal_hpack(
                                payload, i + 2, value_length
                            )

                        headers.append((name, value))
                        i += 2 + value_length
                    else:
                        name_length = payload[i + 1] & 0x7F

                        if payload[i] & 0x7F:
                            name = self.decode_huffman(
                                payload[i + 2:i + 2 + name_length]
                            )
                        else:
                            name = self.decode_string_literal_hpack(
                                payload, i + 2, name_length
                            )

                        i += 2 + name_length
                        value_length = payload[i] & 0x7F

                        if payload[i] & 0x80:
                            value = self.decode_huffman(
                                payload[i + 1:i + 1 + value_length]
                            )
                        else:
                            value = self.decode_string_literal_hpack(
                                payload, i + 1, value_length
                            )

                        i += 1 + value_length
                        headers.append((name, value))

            return headers
        except:
            return headers

    def encode_integer(self, value, prefix_bits):
        max_prefix_value = (1 << prefix_bits) - 1
        if value < max_prefix_value:
            return bytes([value])
        result = [max_prefix_value]
        value -= max_prefix_value
        while value >= 128:
            result.append((value % 128) + 128)
            value //= 128
        result.append(value)
        return bytes(result)

    def encode_string(self, value, flag=False):
        encoded_string = value.encode("utf-8")
        self.encode_integer(len(encoded_string), 7)
        return encoded_string

    def encode_header(self, name, value, dynamic_table, add_to_dynamic_table_flag=True):

        for idx, (n, v) in enumerate(self.hpack_static_table):
            if name == n and value == v:
                encoded_integer = self.encode_integer(idx + 1, 7)
                return bytes([encoded_integer[0] | 0x80]) + bytes(encoded_integer[1:])

        for idx, (n, v) in enumerate(dynamic_table.get_table()):
            if name == n and value == v:
                encoded_integer = self.encode_integer(idx + 62, 7)
                return bytes([encoded_integer[0] | 0x80]) + bytes(encoded_integer[1:])

        for idx, (n, _) in enumerate(self.hpack_static_table):
            if name == n:
                encoded_name_index = bytearray(self.encode_integer(idx + 1, 6))
                encoded_name_index[0] |= 0x40

                value_length = self.encode_integer(len(value), 7)
                encoded_value = self.encode_string(value)

                if add_to_dynamic_table_flag:
                    dynamic_table.add_entry(name, value)

                return bytes(encoded_name_index) + bytes(value_length) + encoded_value

        for idx, (n, _) in enumerate(dynamic_table.get_table()):
            if name == n:
                encoded_name_index = self.encode_integer(idx + 62, 6)
                value_length = self.encode_integer(len(value), 7)
                encoded_value = self.encode_string(value)

                if add_to_dynamic_table_flag:
                    dynamic_table.add_entry(name, value)

                return bytes(encoded_name_index) + bytes(value_length) + encoded_value

        encoded_name = self.encode_string(name)
        encoded_value = self.encode_string(value)

        name_length_encoding = self.encode_integer(len(name), 7)
        value_length_encoding = self.encode_integer(len(value), 7)

        if add_to_dynamic_table_flag:
            dynamic_table.add_entry(name, value)

        return (
            bytes(name_length_encoding)
            + bytes(value_length_encoding)
            + encoded_name
            + encoded_value
        )