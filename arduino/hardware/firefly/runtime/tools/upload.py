#!/usr/bin/env python3
"""Seal Runtime SDK builds and upload only to an identified FireFLY UF2 drive."""
import argparse
import os
from pathlib import Path
import struct
import sys
from uf2 import seal, convert


def validate(data):
    if not data or len(data)%512 or len(data)>151*512:
        raise ValueError('Invalid FireFLY application UF2 length')
    image=b''.join(data[p+32:p+288] for p in range(0,len(data),512))
    size=struct.unpack_from('<I',image,8)[0]
    if not 64<=size<=38656 or convert(image[:size])!=data:
        raise ValueError('Invalid FireFLY application UF2 contents or checksum')


def identify(root):
    root=Path(root).resolve(strict=True)
    info=root/'INFO_UF2.TXT'
    if not root.is_dir() or info.is_symlink(): raise ValueError('Not a FireFLY drive folder')
    with info.open('rb') as stream: data=stream.read(4097)
    if len(data)>4096: raise ValueError('Invalid board information')
    lines=data.decode('utf-8').splitlines()
    if not (any(s.startswith('UF2 Bootloader FireFLY Runtime ') for s in lines)
            and 'Model: FireFLY CH32X035F8U6' in lines
            and 'Board-ID: CH32X035-FireFLY-castellated-v1' in lines):
        raise ValueError('Drive is not a compatible FireFLY runtime')
    return root


def mounted_drives():
    roots=[]
    if sys.platform=='darwin': bases=[Path('/Volumes')]
    elif os.name=='nt':
        bases=[];roots=[Path(chr(c)+':/') for c in range(ord('D'),ord('Z')+1)]
    else:
        bases=[Path('/media'),Path('/run/media'),Path('/mnt')]
        for base in list(bases[:2]):
            try:bases.extend(p for p in base.iterdir() if p.is_dir())
            except OSError:pass
    for base in bases:
        try:roots.extend(base.iterdir())
        except OSError:pass
    found=set()
    for root in roots:
        try:found.add(identify(root))
        except (OSError,ValueError,UnicodeError):pass
    return sorted(found)


def upload(data,root):
    validate(data)
    root=identify(root)
    target=root/'Sketch.uf2'
    if target.is_symlink():raise ValueError('Refusing a symbolic-link destination')
    # No temporary files or atomic rename on the virtual UF2 disk.
    with target.open('wb') as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    build=sub.add_parser('convert');build.add_argument('binary',type=Path);build.add_argument('output',type=Path)
    send=sub.add_parser('upload');send.add_argument('uf2',type=Path);send.add_argument('--drive',type=Path)
    sub.add_parser('list')
    args=parser.parse_args()
    if args.command=='convert':
        data=seal(args.binary.read_bytes());args.binary.write_bytes(data);args.output.write_bytes(convert(data))
        print('FireFLY UF2:',args.output)
    elif args.command=='list':
        for root in mounted_drives():print(root)
    else:
        data=args.uf2.read_bytes();validate(data)
        drives=[identify(args.drive)] if args.drive else mounted_drives()
        if len(drives)!=1:
            raise ValueError('Connect exactly one mounted FIREFLY drive. Install the resident using factory ISP first; if the drive will not mount, use recovery. Found '+str(len(drives))+' compatible drives.')
        upload(data,drives[0]);print('UF2 written and flushed to '+str(drives[0])+'. Check the board; installation was not read back.')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,UnicodeError) as error:sys.exit(str(error))
