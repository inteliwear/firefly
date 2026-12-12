ENTRY(ff_setup)
EXTERN(ff_setup ff_loop)
MEMORY { FLASH(rx): ORIGIN = 0x6000, LENGTH = 0x9700
         RAM(rwx): ORIGIN = 0x20003000, LENGTH = 6K }
SECTIONS {
 .header : {
  LONG(0x31504146) LONG(1) LONG(_image_end - 0x6000) LONG(ff_setup) LONG(ff_loop)
  LONG(_data_load) LONG(ADDR(.data)) LONG(SIZEOF(.data))
  LONG(ADDR(.bss)) LONG(SIZEOF(.bss)) LONG(_init_start) LONG(_init_end)
  LONG(0) LONG(0) LONG(0) LONG(0)
 } > FLASH
 .text ALIGN(4) : { *(.text*) *(.rodata*) . = ALIGN(4); } > FLASH
 .init_array ALIGN(4) : { _init_start = .; KEEP(*(SORT(.init_array.*))) KEEP(*(.init_array)) _init_end = .; } > FLASH
 _data_load = ALIGN(., 4);
 .data : AT ( _data_load ) { *(.data*) *(.sdata*) . = ALIGN(4); } > RAM
 _image_end = _data_load + SIZEOF(.data);
 .bss (NOLOAD) : { *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); } > RAM
 /DISCARD/ : { *(.comment*) *(.eh_frame*) }
 ASSERT(_image_end<=0xF700,"Application exceeds slot")
}
