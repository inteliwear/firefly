#include "pins_arduino.h"
#ifdef FIREFLY_CASTELLATED
const PinName digitalPin[] = {PB_3, PB_0, PA_6, PA_3, PA_2, PB_1, PB_11, PA_4};
#else
const PinName digitalPin[] = {PA_3, PA_6, PB_0, PB_3, PC_19, PB_1, PB_11, PA_4};
#endif
// Analog aliases retain their MCU channels across PCB revisions.
// PA3 ADC support varies by silicon; it is deliberately not an analog alias.
#ifdef FIREFLY_CASTELLATED
const uint32_t analogInputPin[] = {D2, D1, TOUCH};
#else
const uint32_t analogInputPin[] = {D1, D2, TOUCH};
#endif
