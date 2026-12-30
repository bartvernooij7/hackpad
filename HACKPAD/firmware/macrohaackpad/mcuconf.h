#pragma once

#include_next <mcuconf.h>

// Enable I2C1 for XIAO RP2040 pins GP6 (SDA) and GP7 (SCL).
#undef RP_I2C_USE_I2C0
#define RP_I2C_USE_I2C0 FALSE

#undef RP_I2C_USE_I2C1
#define RP_I2C_USE_I2C1 TRUE
