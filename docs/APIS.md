# Data services (APIs)

Checked on 24 December 2026. "Tested" means a real request was sent and the reply was read.

## Connected, no key needed

| Service | Used for | Limits |
|---|---|---|
| [Agmarknet](https://agmarknet.gov.in) (Government of India) | Daily mandi prices | Undocumented, may change |
| [Open-Meteo](https://open-meteo.com/en/terms) | Forecast, recent weather for watering, past seasons for the simulator | Non-commercial use only; under 10,000 calls a day, 5,000 an hour, 600 a minute |
| [NASA POWER](https://power.larc.nasa.gov/) | 25-year average weather on the crop page | None found for single points |

## Connected, needs your key

| Service | Used for | How to get it |
|---|---|---|
| [data.gov.in](https://data.gov.in) (Government of India) | Backup mandi prices (today only) when Agmarknet is down | Register, open Dashboard, then My Account, and press "Generate Key". Set `DATA_GOV_IN_API_KEY` |
| [NVIDIA API catalog](https://build.nvidia.com) | "Ask a question" page | Sign up, create a key, set `NVIDIA_API_KEY`. Free trial with rate limits |

Both keys can also go in a `.env` file in the project folder, which Git ignores. Without them the app still works,
but has no backup for mandi prices and no "Ask a question" answers.

District yields also come from data.gov.in, but they are saved in `india/data/yields.json`, so showing them needs no
key. To rebuild that file: `python -m india.build_yields`.

data.gov.in can be slow: on 24 December 2026 the price service stopped answering for a few minutes.

The default model is `nvidia/nemotron-3.5-super-vl-120b-a12b`. NVIDIA retires models: the earlier default stopped on
15 November 2026. If answers stop with "410 Gone", pick a current one from https://build.nvidia.com/models and set
`LLM_MODEL`.

For the assistant, any service with the same request format works too: set `LLM_BASE_URL` and `LLM_MODEL`.

## Not usable now

| Service | Why |
|---|---|
| [India Meteorological Department](https://mausam.imd.gov.in/responsive/apis.php) | Accepts only approved server addresses. Apply once the site has a fixed address |
| [Bhashini](https://bhashini.gov.in) (translation and voice) | Registration is reviewed; commercial use needs approval |
| AgriStack | Open to authorised organisations only |
| myScheme | Refuses requests without a key; no public sign-up was found |
| [SoilGrids](https://rest.isric.org) | Did not answer in several tries |

Never put keys in the code or in Git. Set them in the server's environment.
