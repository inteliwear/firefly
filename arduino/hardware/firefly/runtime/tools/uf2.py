#!/usr/bin/env python3
"""FireFLY runtime image validation, checksumming and UF2 conversion."""
import struct, zlib
APP_BASE=0x6000
APP_LIMIT=0xF700
FAMILY_ID=0x9CB1D728
def factory_command():
    block=bytearray(512)
    struct.pack_into('<8I',block,0,0x0A324655,0x9E5D5157,0x2001,0,32,0,1,FAMILY_ID)
    token=b'FireFLY factory ISP request v1\r\n'
    block[32:32+len(token)]=token
    struct.pack_into('<I',block,508,0x0AB16F30)
    return bytes(block)
def image_crc(data):
    return zlib.crc32(data[:48]+b'\0'*4+data[52:]) & 0xffffffff
def seal(data):
    data=bytearray(data)
    if len(data)<64 or len(data)>APP_LIMIT-APP_BASE:
        raise ValueError('Image does not fit the FireFLY application slot')
    magic,abi,size=struct.unpack_from('<III',data)
    if (magic,abi,size)!=(0x31504146,1,len(data)):
        raise ValueError('Expected a Runtime SDK image, not a legacy Arduino binary')
    struct.pack_into('<I',data,48,image_crc(data))
    return bytes(data)
def convert(data):
    data=seal(data)
    count=(len(data)+255)//256
    tag=struct.unpack_from('<I',data,48)[0]
    blocks=[]
    for i in range(count):
        b=bytearray(512)
        struct.pack_into('<8I',b,0,0x0A324655,0x9E5D5157,0x2000,APP_BASE+i*256,256,i,count,FAMILY_ID)
        b[32:288]=data[i*256:(i+1)*256].ljust(256,b'\xff')
        struct.pack_into('<I',b,288,tag)
        struct.pack_into('<I',b,508,0x0AB16F30)
        blocks.append(b)
    return b''.join(blocks)
if __name__=='__main__':
    import argparse,pathlib
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('binary',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    a.output.write_bytes(convert(a.binary.read_bytes()))
