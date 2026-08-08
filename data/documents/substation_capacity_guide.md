# Substation Capacity and Rating Guide

## Understanding Capacity Ratings

Nameplate rating: maximum continuous load under ideal conditions (25°C ambient)
Summer rating: reduced capacity during high ambient temperatures
Emergency rating: maximum load for short duration (2 hours maximum)

## Temperature Derating

Transformer capacity reduces with ambient temperature:
- Below 25°C: full nameplate capacity available
- 25-30°C: 97% of nameplate capacity
- 30-35°C: 93% of nameplate capacity
- 35-40°C: 88% of nameplate capacity
- Above 40°C: 82% of nameplate capacity — mandatory inspection required

## Overload Threshold Definition

The 95% capacity threshold used in the AI risk model represents:
- 95% of summer-derated nameplate capacity
- Accounts for measurement uncertainty and instrument error
- Provides 5% safety margin before emergency ratings are reached

Exceeding 95% for more than 15 minutes requires immediate action.
Exceeding 100% for any duration risks transformer damage.
Exceeding 110% for more than 5 minutes risks catastrophic failure.

## AI Model Integration

The SmartGrid-X demand forecasting model predicts regional MW demand.
The overload risk classifier outputs probability of exceeding the 95% threshold.

When overload probability exceeds:
- 30%: Begin monitoring at 5-minute intervals
- 50%: Alert generation dispatch, prepare reserves
- 70%: Activate reserves, notify operations manager
- 90%: Implement full incident response protocol

## Lag Feature Interpretation

The AI model uses lag_1h (last hour demand) as its strongest predictor.
If the model shows high overload probability and lag_1h is already elevated,
this indicates demand is on a rising trajectory — act immediately.
If lag_1h is below average but overload probability is high,
the driver is likely weather — check heat_index and temperature SHAP values.