---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T14:15:04-06:00"
---

# Check the CCTTI prediction study offline

Use Python 3.13 at the repository root. The [replay requirements](../../../requirements-replay.txt) cover scoring and tests. Install them first in a virtual environment if needed.

```sh
python3 -m venv .venv
.venv/bin/python3 -m pip install -r requirements-replay.txt
.venv/bin/python3 execution/cctti_predict.py score --out .tmp/disposable/cctti-predict-replay
.venv/bin/python3 -m unittest discover -s tests -p 'test_cctti_predict.py'
```

The [scorer](../../../execution/cctti_predict.py) checks the two plans, rebuilds the image-only predictions and verifies crop masks and band arrays. It verifies the original NDVI and simplified scores in the two archives. It also recalculates the 2021 win roster and minimum-distance pair assignment. The [statistics](../../../execution/cctti_prediction_stats.py) treat repeated years as belonging to the same location. The regression test checks the three CSVs, summary and figure.

## Evidence sequence

| Local Git record | Fixed before evaluation | Inputs and outputs |
|---|---|---|
| `c3e0a0c` | [Image predictor and evaluation plan](protocol.md) | Develop on six known cases. Reserve 36 other locations and two later springs at the three original sites. |
| `9495abc` | [Archive predictions](archive-predictions.json) | 71 decisions from the [existing land samples](../../../evidence/cctti-conditions/land/). One Oregon window had no scene. Two decisions were subsequently ineligible for lack of class pixels. |
| `ea56868` | [Return predictions](return-predictions.json) | Six new [land samples](../../../evidence/cctti-predict/land/) and the [field inventory](inputs.json). |
| `c39c100` | [Site-history predictions](history-plan.md) | Separate pilot after seeing the first test. The [pilot inventory](history-inputs.json) records acquired inputs. |

These are local records of work order. Earlier scores were known where indicated. The ancillary crop-pair and brightness diagnostics were chosen during analysis.

## Reading the files

- [scores.csv](scores.csv) covers 72 archive windows, six returns and 16 pilot windows, including exclusions. In the archive and returns, flag means the image met both cutoffs. In the pilot, flag means the site won in 2021. Gain means the smaller difference from SAVI and MSAVI2. Win means gain exceeded 0.01. None of the tests uses evaluation labels to choose cases.
- [cases.csv](cases.csv) is the diagnostic record. Brightness is near-infrared plus red reflectance. The close-pair fraction counts winter cereal and comparison pixel pairs within 0.01 NDVI. The brightness gap is their mean winter minus comparison brightness. Columns beginning with `vs_23` or `vs_61` compare winter wheat to spring wheat or fallow land. The wide buffer uses 100 m. Empty class contrasts lack 500 pixels of one class.
- [wheat.csv](wheat.csv) is a post hoc restriction to mapped winter wheat and spring wheat. It keeps the original valid pixels and interiors but requires 500 of each specific crop. Site-years here overlap earlier studies. Do not add their counts to the main experiments.
- [summary.json](summary.json) retains counts, rates, policy comparisons, the original Bucyrus sensitivity check and the paired history pilot. Intervals are percentile intervals conditional on the tested locations. The pilot did not estimate a population interval.

We use [archived field samples](../../../evidence/cctti-conditions/fields/), [transfer inputs](../../../evidence/cctti-transfer/), [original rivals inputs](../../../evidence/cctti-rivals/) and [new field samples](../../../evidence/cctti-predict/fields/). The latter store the annual crop grid, valid mask and four bands on selected pixels in row-major order. Divide packed integers by 10,000 in float32. No private source captures are needed for scoring. Repeating acquisition is a separate experiment because catalogs and processing change.

Contains modified Copernicus Sentinel data (2020–2023) via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). The [USDA Cropland Data Layer](https://www.nass.usda.gov/research-and-science/cropland/sarsfaqs2) uses Sentinel-2 among its inputs. The 2022–23 returns and pilot use direct CropScape rasters. Annual classes measure map agreement. They do not establish true planting dates, surface moisture, or cover-crop termination.
