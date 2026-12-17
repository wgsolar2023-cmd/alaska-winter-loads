# Winter electricity use of metered facilities in Alaskan villages

Processing scripts that turn irregular building-meter readings into checked hourly and 15-minute winter load series, and summarise energy use over 24, 48 and 72 hour windows.

把间隔不齐的建筑电表读数整理成经过核对的冬季逐时和 15 分钟负荷序列，并统计 24、48、72 小时窗口用电量的处理脚本。

## Run

```sh
pip install -r requirements.txt
python3 process.py
python3 grid.py
python3 schools.py
python3 export.py
```

## Check

On 17 December 2026 the four scripts were run in this order on the original input files and reproduced the archived result tables. The time conversion in `process.py` and `grid.py` was changed so that they also run with pandas 3. They do not run from this repository alone, because the meter data are not included.

## Contents

- `process.py` aligns register and power readings, drops inconsistent intervals and builds hourly series
- `grid.py` builds the 15-minute series and checks it against the hourly one
- `schools.py` arranges the hourly school readings
- `export.py` selects winters with at least 95% complete hours and writes the final tables

## Data

No meter readings, derived series or site statistics are published here: being publicly viewable does not give the right to redistribute them. Check the terms of use of the platforms and the wishes of the communities before downloading or publishing.

- Facility meters: ANTHC BMON, https://anthc.bmon.org, saved as JSON from the [BMON v1 API](https://bmon-documentation.readthedocs.io/en/latest/api-data-access.html) in `Raw/`
- School meters: AHFC BMON, https://bms.ahfc.us, saved in `School/`
- `Input/download.csv` lists each downloaded file with the columns `file`, `site`, `label`, `sensor`, `units`, `period`, `rows` and `sha256`
- `Input/Kiana_PCE.csv` is an extract of the ACEP PCE table (commit 4f2420b); `Input/Kiana_2003_January.csv` holds two daily shapes, one read from a published load chart

## Licence and AI use

Code: MIT (`LICENSE`). Third-party data keep their source terms. AI tools helped write this code; see `AI_ASSISTANCE.md`.

Author: Gang Wang (WG Solar Pte Ltd, Singapore), ORCID [0009-0005-6614-9558](https://orcid.org/0009-0005-6614-9558)
