#pragma once
#define ADC_MODULE_ENABLED
#define UART_MODULE_ENABLED
#define TIM_MODULE_ENABLED
#define HWSERIAL_NONE
#define NUM_DIGITAL_PINS 8
#define NUM_ANALOG_INPUTS 3
#define ADC_RESOLUTION 12
#ifdef FIREFLY_CASTELLATED
#define PB3 D0
#define PB0 D1
#define PA6 D2
#define PA3 D3
#define PA2 D4
#else
#define PA3 D0
#define PA6 D1
#define PB0 D2
#define PB3 D3
#define PC19 D4
#endif
#define TOUCH 5
#define PB1 TOUCH
#define LED_LEFT 6
#define LED_RIGHT 7
#define PB11 LED_LEFT
#define PA4 LED_RIGHT
// All hardware SPI pins and I2C pairs are not exposed. Do not steal USB pins.
#define PIN_SPI_SS NUM_DIGITAL_PINS
#define PIN_SPI_MOSI NUM_DIGITAL_PINS
#define PIN_SPI_MISO NUM_DIGITAL_PINS
#define PIN_SPI_SCK NUM_DIGITAL_PINS
#define PIN_WIRE_SDA NUM_DIGITAL_PINS
#define PIN_WIRE_SCL NUM_DIGITAL_PINS
#define TIMER_TONE TIM3
#define TIMER_SERVO TIM2
#define SERIAL_PORT_MONITOR SerialUSB
#define SERIAL_PORT_USBVIRTUAL SerialUSB
#define PIN_SERIAL_RX NUM_DIGITAL_PINS
#define PIN_SERIAL_TX NUM_DIGITAL_PINS
