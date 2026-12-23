"""
Unit Tests for Huffman Coding & Codec Pipeline
Module: tests/test_huffman.py
Role: Piyush & Nikhil
"""

import os
import sys

# Ensure project root is always in sys.path regardless of where pytest is run from
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
import math
from src.huffman import HuffmanTree, HuffmanNode
from src.shannon_fano import ShannonFanoTree
from src.codec import HuffmanCodec


def test_basic_lossless_roundtrip():
    text = "this is an experiential learning project in discrete mathematics"
    tree = HuffmanTree()
    root = tree.build_tree(text)
    codes = tree.get_codes()

    # Encode
    bitstring = HuffmanCodec.encode_to_bitstring(text, codes)
    packed_bytes, padding = HuffmanCodec.pad_bitstring(bitstring)

    # Decode
    unpacked_bits = HuffmanCodec.unpad_and_unpack(packed_bytes, padding)
    decoded = HuffmanCodec.decode_from_bitstring(unpacked_bits, root)

    assert decoded == text
    assert HuffmanCodec.verify_lossless(text, decoded)


def test_prefix_property():
    text = "abracadabra$banana$apple$discrete$graph$tree"
    tree = HuffmanTree()
    tree.build_tree(text)
    codes = tree.get_codes()

    # Check that no code is a prefix of another
    code_list = list(codes.values())
    for i, c1 in enumerate(code_list):
        for j, c2 in enumerate(code_list):
            if i != j:
                assert not c2.startswith(c1), f"Prefix violation: {c1} is prefix of {c2}"


def test_kraft_inequality():
    text = "the quick brown fox jumps over the lazy dog 1234567890"
    tree = HuffmanTree()
    tree.build_tree(text)
    is_valid, kraft_sum = tree.verify_kraft_inequality()
    assert is_valid
    assert kraft_sum <= 1.0 + 1e-9


def test_entropy_bound():
    text = "aaabbbcccdddeeefffggghhhiiijjjkkklll"
    tree = HuffmanTree()
    tree.build_tree(text)
    entropy = tree.calculate_entropy()
    avg_len = tree.calculate_average_code_length()

    # By Shannon's Source Coding Theorem: H(X) <= L(C) < H(X) + 1
    assert avg_len >= entropy - 1e-9
    assert avg_len < entropy + 1.0


def test_single_character_edge_case():
    text = "AAAAAAAAAA"
    tree = HuffmanTree()
    root = tree.build_tree(text)
    codes = tree.get_codes()

    assert codes["A"] == "0"
    bitstring = HuffmanCodec.encode_to_bitstring(text, codes)
    decoded = HuffmanCodec.decode_from_bitstring(bitstring, root)
    assert decoded == text


def test_shannon_fano_vs_huffman_optimality():
    text = "AAAAAAAABBBCCCCDDDEEEFFFGGGHHH"
    huffman = HuffmanTree()
    huffman.build_tree(text)
    huff_len = huffman.calculate_average_code_length()

    sf = ShannonFanoTree()
    sf.build_tree(text)
    sf_len = sf.calculate_average_code_length()

    # Huffman is proven mathematically optimal: L_huff <= L_sf
    assert huff_len <= sf_len + 1e-9


def test_tree_with_history():
    text = "EXPERIENTIAL LEARNING"
    tree = HuffmanTree()
    root, history = tree.build_tree_with_history(text)
    
    assert root is not None
    assert len(history) > 0
    # Step 0 is the initial heap state
    assert history[0]["step"] == 0
    assert "leaf" in history[0]["action"].lower()
    
    # Check that subsequent steps record extractions and merges
    for step in history[1:]:
        assert "step" in step
        assert "action" in step
        assert len(step["extracted"]) == 2
        assert "Internal" in step["merged"]
        assert isinstance(step["heap"], list)
    
    # Codes generated should match regular build_tree
    codes_history = tree.get_codes()
    regular_tree = HuffmanTree()
    regular_tree.build_tree(text)
    assert len(codes_history) == len(regular_tree.get_codes())


def test_decode_rejects_invalid_bit_characters():
    tree = HuffmanTree()
    root = tree.build_tree("abracadabra")

    with pytest.raises(ValueError, match="Invalid bit"):
        HuffmanCodec.decode_from_bitstring("01x0", root)

    single_tree = HuffmanTree()
    single_root = single_tree.build_tree("AAAA")
    with pytest.raises(ValueError, match="Invalid bit"):
        HuffmanCodec.decode_from_bitstring("0a", single_root)
    with pytest.raises(ValueError, match="Invalid bit"):
        HuffmanCodec.decode_from_bitstring("01", single_root)


def test_decode_rejects_truncated_bitstream():
    text = "abracadabra"
    tree = HuffmanTree()
    root = tree.build_tree(text)
    bitstring = HuffmanCodec.encode_to_bitstring(text, tree.get_codes())

    # Truncate mid-codeword (remove last bit of a multi-bit symbol)
    # Find a symbol with code length >= 2 and encode just a prefix of it
    multi_bit_code = next(code for code in tree.get_codes().values() if len(code) >= 2)
    truncated = bitstring + multi_bit_code[:-1]
    with pytest.raises(ValueError, match="Truncated"):
        HuffmanCodec.decode_from_bitstring(truncated, root)


