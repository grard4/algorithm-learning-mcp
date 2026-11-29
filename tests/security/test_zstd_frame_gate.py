import pytest
import zstandard
import sync
import input_limits as limits
from kb import KBError


# Single-segment frame with two one-byte blocks (raw and RLE).
TWO_BLOCKS = bytes.fromhex('28 b5 2f fd 20 02 08 00 00 61 0b 00 00 62')


@pytest.mark.parametrize('expected_id', [None, 'registered'])
def test_block_gate_before_decoder(tmp_path, monkeypatch, expected_id):
    path = tmp_path/'source.zst'
    path.write_bytes(TWO_BLOCKS)
    monkeypatch.setattr(limits, 'BLOCKS_PER_FRAME', 1)
    class Guard:
        def __init__(self, **kwargs): pass
        def stream_reader(self, *args, **kwargs):
            pytest.fail('over-budget frame reached decoder')
    monkeypatch.setattr(sync.zstandard, 'ZstdDecompressor', Guard)
    with pytest.raises(KBError, match='单帧') as exc:
        sync.read_bytes(path, expected_id=expected_id)
    assert exc.value.code == 'TOO_LARGE'


def test_shared_input_block_limit(tmp_path, monkeypatch):
    path = tmp_path/'source.zst'
    skip = bytes.fromhex('50 2a 4d 18 00 00 00 00')
    path.write_bytes(TWO_BLOCKS + skip + TWO_BLOCKS)
    monkeypatch.setattr(limits, 'BLOCKS_PER_FRAME', 2)
    monkeypatch.setattr(limits, 'BLOCKS_PER_INPUT', 4)
    assert sync.read_bytes(path) == b'abab'
    monkeypatch.setattr(limits, 'BLOCKS_PER_INPUT', 3)
    with pytest.raises(KBError, match='总数'):
        sync.read_bytes(path)
    monkeypatch.setattr(limits, 'EVENTS', 2)
    with pytest.raises(KBError, match='帧超过数量'):
        sync.read_bytes(path)


@pytest.mark.parametrize('tail', ['','01','07 00 00','19 00 00 61 62 63','08 00 00 61'])
def test_invalid_block_boundaries(tmp_path, tail):
    path = tmp_path/'source.zst'
    path.write_bytes(TWO_BLOCKS[:6] + bytes.fromhex(tail))
    with pytest.raises(KBError) as exc:
        sync.read_bytes(path)
    assert exc.value.code == 'INVALID_LOG'


def test_registered_header_across_frames(tmp_path):
    path = tmp_path/'registered.zst'
    encoder = zstandard.ZstdCompressor()
    line = b'{"type":"session_meta","payload":{"id":"ok"}}\n'
    path.write_bytes(encoder.compress(line[:7]) + encoder.compress(line[7:] + b'body'))
    assert sync.read_bytes(path, expected_id='ok') == line + b'body'
    with pytest.raises(KBError) as exc:
        sync.read_bytes(path, expected_id='other')
    assert exc.value.code == 'INVALID_DISCOVERY_BOUNDARY'


@pytest.mark.parametrize('content', [b'', b'x'])
def test_stops_before_decoding_excess_frames(tmp_path, monkeypatch, content):
    frame = zstandard.ZstdCompressor().compress(content)
    path = tmp_path/'many.zst'
    path.write_bytes(frame * 10000)
    monkeypatch.setattr(limits, 'EVENTS', 3)
    real = zstandard.ZstdDecompressor
    seen = []

    class CountingDecoder:
        def __init__(self, **kwargs):
            self.decoder = real(**kwargs)

        def stream_reader(self, source, **kwargs):
            with source.getbuffer() as buffer:
                length = len(buffer)
            seen.append(length)
            assert len(seen) <= 3, 'decoded an over-budget frame'
            assert length == len(frame), 'first decoder received unchecked frames'
            return self.decoder.stream_reader(source, **kwargs)

        def decompressobj(self):
            pytest.fail('second unbounded decompression pass')

    monkeypatch.setattr(sync.zstandard, 'ZstdDecompressor', CountingDecoder)
    with pytest.raises(KBError) as exc:
        sync.read_bytes(path)
    assert exc.value.code == 'TOO_LARGE'
    assert len(seen) == 3


@pytest.mark.parametrize('count', [1, 2, 3])
def test_legal_frame_boundary(tmp_path, monkeypatch, count):
    monkeypatch.setattr(limits, 'EVENTS', 3)
    path = tmp_path/'legal.zst'
    path.write_bytes(zstandard.ZstdCompressor(write_checksum=True).compress(b'abc') * count)
    assert sync.read_bytes(path) == b'abc' * count


@pytest.mark.parametrize('kind', ['truncated', 'invalid', 'mixed', 'output', 'skippable', 'truncated_skip'])
def test_invalid_and_resource_boundaries(tmp_path, monkeypatch, kind):
    frame = zstandard.ZstdCompressor().compress(b'abc' * 1000)
    skip = (0x184D2A50).to_bytes(4, 'little') + (2).to_bytes(4, 'little') + b'ok'
    data = {'truncated': frame[:-1], 'invalid': b'garbage', 'mixed': frame + b'garbage',
            'output': frame, 'skippable': skip + frame, 'truncated_skip': skip[:-1]}[kind]
    path = tmp_path/'input.zst'
    path.write_bytes(data)
    if kind == 'output':
        monkeypatch.setattr(limits, 'DECOMPRESSED_BYTES', 2999)
    if kind == 'skippable':
        assert sync.read_bytes(path) == b'abc' * 1000
    else:
        with pytest.raises(KBError) as exc:
            sync.read_bytes(path)
        assert exc.value.code == ('TOO_LARGE' if kind == 'output' else 'INVALID_LOG')


@pytest.mark.parametrize('size', [0, 1, 255, 256, 131072, 300000])
@pytest.mark.parametrize('content_size', [True, False])
def test_actual_025_frame_encodings(tmp_path, size, content_size):
    import os
    data = os.urandom(size)
    path = tmp_path/'encoded.zst'
    path.write_bytes(zstandard.ZstdCompressor(write_content_size=content_size, write_checksum=True).compress(data))
    assert sync.read_bytes(path) == data


def test_every_truncation_and_corrupt_checksum(tmp_path):
    frame = zstandard.ZstdCompressor(write_checksum=True).compress(b'proof' * 100)
    path = tmp_path/'truncated.zst'
    for end in range(len(frame)):
        path.write_bytes(frame[:end])
        with pytest.raises(KBError) as exc:
            sync.read_bytes(path)
        assert exc.value.code == 'INVALID_LOG'
    path.write_bytes(frame[:-1] + bytes([frame[-1] ^ 1]))
    with pytest.raises(KBError):
        sync.read_bytes(path)
