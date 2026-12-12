ENTRY(_start)
MEMORY { FLASH(rx): ORIGIN = 0, LENGTH = 24K
         RAM(rwx): ORIGIN = 0x20000000, LENGTH = 12K }
SECTIONS {
 .init : { KEEP(*(.init)) } > FLASH
 .vector ALIGN(64) : { KEEP(*(.vector)) } > FLASH
 .api 0x400 : { KEEP(*(.ff_api)) } > FLASH
 .text : { *(.text*) *(.rodata*) } > FLASH
 .preinit_array : { PROVIDE_HIDDEN(__preinit_array_start = .); KEEP(*(.preinit_array)) PROVIDE_HIDDEN(__preinit_array_end = .); } > FLASH
 .init_array : { PROVIDE_HIDDEN(__init_array_start = .); KEEP(*(SORT(.init_array.*))) KEEP(*(.init_array)) PROVIDE_HIDDEN(__init_array_end = .); } > FLASH
 .fini_array : { PROVIDE_HIDDEN(__fini_array_start = .); KEEP(*(.fini_array*)) PROVIDE_HIDDEN(__fini_array_end = .); } > FLASH
 .data : { _data_vma = .; *(.ramfunc*) *(.data*) *(.sdata*) . = ALIGN(4); _edata = .; } > RAM AT> FLASH
 _data_lma = LOADADDR(.data);
 __global_pointer$ = ADDR(.data)+0x800;
 .bss (NOLOAD) : { _sbss = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
 .noinit (NOLOAD) : { *(.noinit*) } > RAM
 _end = .; end = .; _heap_end = 0x20002000; _eusrstack = 0x20003000;
 ASSERT(_ebss < 0x20002000,"Resident RAM exceeds 8K; 4K reserved for shared stack")
 ASSERT(LOADADDR(.data)+SIZEOF(.data)<=0x6000,"Resident overlaps application")
}
