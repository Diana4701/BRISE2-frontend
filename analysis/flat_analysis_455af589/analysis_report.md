# Flat Neuroevolution Analysis

Source: `/Users/malte/Documents/Uni/SoSe26/NeuroEvolution/BRISE2/main_node/Results/exp_neuroevolution_2_455af589876156481f53c9dffabe925718f00866.yaml`  
Measured configurations: **200**. Fitness is treated as **higher is better**.

## Main Insights

- Fitness ranged from 34019.4 to 88866.8, with median 76456.0.
- The best configuration appeared at evaluation 157 with fitness 88866.8.
- The most important random-forest feature was `pointSensorDistance` (permutation importance 0.282); 5-fold cross-validated R-squared was 0.499.
- Fitness versus evaluation order had Spearman rho=+0.341 (p=7.686e-07); the second-half median changed by +2747.0.
- BRISE produced 134 model-guided and 66 sampled/fallback configurations.
- Parameter associations and importance describe this adaptive search sample; they are not isolated causal effects because parameters changed jointly and later proposals depended on earlier outcomes.

## Fitness Summary

| count | mean | median | std | minimum | q25 | q75 | maximum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 200.0000 | 76048.8179 | 76455.9922 | 6385.6844 | 34019.3945 | 73452.8457 | 80201.9883 | 88866.7812 |

## Parameter Associations

| parameter | minimum | maximum | median_all | median_top_10_percent | top10_minus_all_median | spearman_rho | spearman_p_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raySensorDistance | 0.0100 | 1.0000 | 0.1936 | 0.0199 | -0.1737 | -0.5016 | 0.0000 |
| mutateRemoveConnRate | 0.0000 | 1.0000 | 0.2421 | 0.0000 | -0.2421 | -0.4735 | 0.0000 |
| pointSensorDistance | 0.0100 | 0.2000 | 0.1677 | 0.2000 | 0.0323 | 0.4714 | 0.0000 |
| maxAgentTurn | 0.0100 | 1.0000 | 0.7830 | 0.9062 | 0.1232 | 0.4187 | 0.0000 |
| mutateAddNeuronRate | 0.0000 | 1.0000 | 0.7658 | 0.9066 | 0.1408 | 0.4161 | 0.0000 |
| mutateConnWeightRate | 0.0000 | 1.0000 | 0.2978 | 0.0332 | -0.2646 | -0.3665 | 0.0000 |
| crossoverRate | 0.0000 | 1.0000 | 0.7965 | 0.8102 | 0.0137 | 0.3521 | 0.0000 |
| maxAgentSpeed | 0.0010 | 0.0200 | 0.0146 | 0.0154 | 0.0009 | 0.3255 | 0.0000 |
| mutateAddConnRate | 0.0000 | 1.0000 | 0.4459 | 0.6448 | 0.1990 | 0.1036 | 0.1443 |

## Standardized Robust Regression

| parameter | standardized_coefficient | std_error_hc3 | ci_95_low | ci_95_high | p_value | model_r_squared |
| --- | --- | --- | --- | --- | --- | --- |
| pointSensorDistance | 0.2970 | 0.0777 | 0.1448 | 0.4493 | 0.0001 | 0.5656 |
| mutateRemoveConnRate | -0.2410 | 0.0572 | -0.3531 | -0.1289 | 0.0000 | 0.5656 |
| maxAgentTurn | 0.2133 | 0.0724 | 0.0714 | 0.3552 | 0.0032 | 0.5656 |
| maxAgentSpeed | 0.1909 | 0.0728 | 0.0482 | 0.3337 | 0.0087 | 0.5656 |
| crossoverRate | 0.1799 | 0.0633 | 0.0559 | 0.3039 | 0.0045 | 0.5656 |
| mutateConnWeightRate | -0.1201 | 0.0864 | -0.2895 | 0.0493 | 0.1647 | 0.5656 |
| mutateAddConnRate | 0.1184 | 0.0643 | -0.0076 | 0.2444 | 0.0654 | 0.5656 |
| mutateAddNeuronRate | 0.0426 | 0.0694 | -0.0934 | 0.1786 | 0.5392 | 0.5656 |
| raySensorDistance | -0.0018 | 0.0930 | -0.1841 | 0.1805 | 0.9845 | 0.5656 |

## Random-Forest Importance

| parameter | permutation_importance_mean | permutation_importance_std | random_forest_cv_r_squared |
| --- | --- | --- | --- |
| pointSensorDistance | 0.2815 | 0.0387 | 0.4992 |
| mutateRemoveConnRate | 0.2180 | 0.0236 | 0.4992 |
| raySensorDistance | 0.1280 | 0.0164 | 0.4992 |
| crossoverRate | 0.1030 | 0.0143 | 0.4992 |
| maxAgentSpeed | 0.1005 | 0.0168 | 0.4992 |
| maxAgentTurn | 0.0784 | 0.0099 | 0.4992 |
| mutateConnWeightRate | 0.0475 | 0.0046 | 0.4992 |
| mutateAddConnRate | 0.0443 | 0.0076 | 0.4992 |
| mutateAddNeuronRate | 0.0253 | 0.0025 | 0.4992 |

## Search Diagnostics

| spearman_search_index_vs_fitness | p_value | first_half_median | second_half_median | second_minus_first_median | best_first_half | best_second_half | model_guided_count | sampled_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.3411 | 0.0000 | 75060.1875 | 77807.1953 | 2747.0078 | 87117.6250 | 88866.7812 | 134.0000 | 66.0000 |

| proposal_source | count | mean | median | std | maximum |
| --- | --- | --- | --- | --- | --- |
| sampled/fallback | 66.0000 | 70908.5957 | 72494.9805 | 6729.0346 | 79069.9922 |
| model-guided | 134.0000 | 78580.5692 | 77965.9570 | 4394.6904 | 88866.7812 |

## Best Configurations

| search_index | model_guided | fitness | crossoverRate | maxAgentSpeed | maxAgentTurn | mutateAddConnRate | mutateAddNeuronRate | mutateConnWeightRate | mutateRemoveConnRate | pointSensorDistance | raySensorDistance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 157.0000 | True | 88866.7812 | 1.0000 | 0.0147 | 1.0000 | 0.1050 | 0.5952 | 0.1052 | 0.0000 | 0.1624 | 0.0100 |
| 151.0000 | True | 88760.0547 | 0.8996 | 0.0174 | 0.7536 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.2000 | 0.0100 |
| 130.0000 | True | 87842.0312 | 0.7197 | 0.0052 | 0.9827 | 0.1926 | 1.0000 | 0.0260 | 0.0411 | 0.1883 | 0.0100 |
| 86.0000 | True | 87117.6250 | 0.7290 | 0.0200 | 0.7087 | 0.4287 | 1.0000 | 0.0000 | 0.0000 | 0.2000 | 0.1005 |
| 178.0000 | True | 86609.8203 | 0.6112 | 0.0200 | 0.4375 | 1.0000 | 1.0000 | 0.0000 | 0.0424 | 0.1807 | 0.0100 |
| 150.0000 | True | 86307.2578 | 0.9002 | 0.0147 | 0.9817 | 0.4284 | 0.8767 | 0.0663 | 0.0556 | 0.2000 | 0.1457 |
| 147.0000 | True | 86066.2734 | 0.4672 | 0.0139 | 0.9445 | 0.3429 | 0.8922 | 0.5261 | 0.0576 | 0.2000 | 0.1593 |
| 141.0000 | True | 85890.8125 | 0.8055 | 0.0053 | 1.0000 | 1.0000 | 1.0000 | 0.5842 | 0.0000 | 0.2000 | 0.0100 |
| 162.0000 | True | 85870.3359 | 0.5931 | 0.0102 | 1.0000 | 0.6506 | 0.7660 | 0.0000 | 0.0000 | 0.2000 | 0.0765 |
| 145.0000 | True | 85862.9219 | 0.5984 | 0.0161 | 1.0000 | 0.5147 | 0.5894 | 0.0000 | 0.0000 | 0.1968 | 0.0100 |

## Top-Decile Boundary Usage

Counts indicate how many of the top 20 configurations used an observed search boundary.

| parameter | observed_minimum | observed_maximum | top10_at_observed_minimum | top10_at_observed_maximum |
| --- | --- | --- | --- | --- |
| crossoverRate | 0.0000 | 1.0000 | 0.0000 | 4.0000 |
| maxAgentSpeed | 0.0010 | 0.0200 | 0.0000 | 4.0000 |
| maxAgentTurn | 0.0100 | 1.0000 | 0.0000 | 6.0000 |
| mutateAddConnRate | 0.0000 | 1.0000 | 0.0000 | 5.0000 |
| mutateAddNeuronRate | 0.0000 | 1.0000 | 0.0000 | 9.0000 |
| mutateConnWeightRate | 0.0000 | 1.0000 | 8.0000 | 0.0000 |
| mutateRemoveConnRate | 0.0000 | 1.0000 | 13.0000 | 0.0000 |
| pointSensorDistance | 0.0100 | 0.2000 | 0.0000 | 11.0000 |
| raySensorDistance | 0.0100 | 1.0000 | 10.0000 | 0.0000 |

## Best-Run Diagnostics

- Final success rate: 0.9597
- Final median steps to goal: 100.0
- Final median time efficiency: 0.9500
- Final mean path efficiency: 0.9024
- First goal generation: 1
- Recorded generations: 20

## Plots

![fitness_distribution_and_convergence.png](fitness_distribution_and_convergence.png)
![parameter_relationships.png](parameter_relationships.png)
![parameter_importance.png](parameter_importance.png)
![best_configuration_generations.png](best_configuration_generations.png)

## Interpretation Limits

- BRISE adaptively selected later configurations using earlier fitness results, so observations are not independent random samples.
- Each configuration has one recorded Unity task, so stochastic robustness across independent seeds cannot be estimated.
- Spearman correlations are marginal associations and can differ from multivariable or nonlinear model results.
- Random-forest permutation importance is computed after fitting all observed data; its cross-validated R-squared is reported separately as a generalization check.
- Only the current best configuration retains detailed generation diagnostics in the BRISE report.
