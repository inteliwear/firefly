#include "pins_arduino.h"
#ifdef FIREFLY_CASTELLATED
const PinName digitalPin[] = {PA_3, PA_6, PB_0, PB_3, PA_2, PB_1, PB_11, PA_4};
#else
const PinName digitalPin[] = {PA_3, PA_6, PB_0, PB_3, PC_19, PB_1, PB_11, PA_4};
#endif
// A0 = D1 / PA6, A1 = D2 / PB0, A2 = central touch / PB1.
// PA3 ADC support varies by silicon; it is deliberately not an analog alias.
const uint32_t analogInputPin[] = {D1, D2, TOUCH};
