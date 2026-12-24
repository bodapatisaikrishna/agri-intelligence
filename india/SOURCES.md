# Data sources

| File / service | Source | Terms |
|---|---|---|
| `data/msp.csv` | [Below-MSP](https://github.com/HalcyonVector/Below-MSP-Distress-Sale-Early-Warning) at `59dba38879342da709316773312c82cf5e5d8320`; every row links the PIB press release it came from | MIT, © 2026 Sagnik (notice below) |
| `mandi.py` request format | Same project | MIT |
| `data/districts.json` names | [Indian-state-district-json](https://github.com/KTBsomen/Indian-state-district-json), taken from igod.gov.in | MIT, see that repository |
| `data/districts.json` coordinates | [Open-Meteo geocoding](https://open-meteo.com/en/docs/geocoding-api) (GeoNames, CC BY 4.0). Point is the district's main town. 15 towns the geocoder lacks were entered by hand and are approximate | CC BY 4.0 |
| Usual weather per season (`climate.py`) | [NASA POWER](https://power.larc.nasa.gov/) climatology, 2001 to 2025 | No key needed |
| Forecast and recent weather | [Open-Meteo](https://open-meteo.com/en/terms) | CC BY 4.0; the free service is for non-commercial use only |
| Live mandi prices | [Agmarknet](https://agmarknet.gov.in), Government of India | The API is public but undocumented and may change; no reuse terms were found |
| `data/yields.json`, built by `build_yields.py` | [District-wise, season-wise crop production statistics from 1997](https://www.data.gov.in/resource/district-wise-season-wise-crop-production-statistics-1997), Ministry of Agriculture & Farmers Welfare, read on 24 December 2026 | Published on the Government of India's open data site; see its [terms](https://www.data.gov.in) |
| Backup mandi prices | [Current daily price of various commodities](https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi), data.gov.in | Same; needs a free key |

Yields are the last five years on record in each district. Milled rice is shown as
paddy (x 1.5), cotton lint as raw cotton (34% lint) and 180 kg jute bales as weight.
These factors are standard approximations. Years that are clearly typing errors and
districts with under 100 ha of the crop are left out.

MSP changes every season. Add the new rows to `data/msp.csv` when the Cabinet
announces them (kharif around May-June, rabi around September-October).

## MIT licence notice

MIT License

Copyright (c) 2026 Sagnik

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

MIT License

Copyright (c) 2026 somen das

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
