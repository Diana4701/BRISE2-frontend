# Hierarchical Activation Analysis

Source: `/Users/malte/Documents/Uni/SoSe26/NeuroEvolution/BRISE2/main_node/Results/exp_neuroevolution_hie_activation_acddd2be51d689c3e81ec5a9d010c3a52973e143.yaml`  
Measured configurations: **200**. Fitness is treated as **higher is better**.

## Main Insights

- Separate has the higher typical fitness: median 72201.8 versus 66380.2 for Shared.
- The raw branch difference is statistically detectable by a two-sided Mann-Whitney test (p=0.0003735); estimated P(Separate > Shared)=0.666.
- The best individual is Shared STanh / STanh with fitness 84519.5.
- After linear adjustment for the other sampled numeric parameters, Shared's coefficient relative to Separate is -3617.0 (95% CI -7075.3 to -158.7, p=0.04037).
- This is an adaptively sampled optimization report, not a randomized controlled experiment. Branch frequencies, activation choices, numeric parameters, and evaluation order are confounded; adjusted models are sensitivity analyses, not causal estimates.

## Branch Summary

| mode | count | mean | median | std | minimum | maximum |
| --- | --- | --- | --- | --- | --- | --- |
| Separate | 52.0000 | 69150.6047 | 72201.8359 | 11560.0352 | 33821.3242 | 83630.3594 |
| Shared | 148.0000 | 60460.6563 | 66380.2305 | 17283.7794 | 111.5428 | 84519.4922 |

## Raw Branch Comparison

| contrast | estimate | ci_95_low | ci_95_high | p_value |
| --- | --- | --- | --- | --- |
| Separate - Shared mean | 8689.9484 | 4483.4112 | 12755.0666 |  |
| Separate - Shared median | 5821.6055 | 2653.6681 | 10142.3171 |  |
| P(Separate > Shared), Mann-Whitney | 0.6661 |  |  | 0.0004 |

## Activation Summary

| mode | hidden_activation | output_activation | count | mean | median | std | minimum | maximum |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Separate | HTanh | OTanh | 14.0000 | 71880.5271 | 75976.0352 | 9594.1532 | 47929.5234 | 83630.3594 |
| Separate | HIdentity | OTanh | 13.0000 | 70314.0015 | 72703.9375 | 12386.0229 | 33821.3242 | 80720.7422 |
| Separate | HTanh | OIdentity | 10.0000 | 71051.4621 | 72342.4297 | 7826.0603 | 53268.2109 | 79596.2656 |
| Separate | HIdentity | ORelu | 1.0000 | 72334.1016 | 72334.1016 |  | 72334.1016 | 72334.1016 |
| Separate | HIdentity | OIdentity | 10.0000 | 65821.0957 | 72024.3750 | 14287.3900 | 36500.1094 | 80477.1641 |
| Shared | STanh | STanh | 75.0000 | 61813.0837 | 67355.2500 | 18239.2526 | 111.5428 | 84519.4922 |
| Separate | HRelu | OIdentity | 2.0000 | 66025.2344 | 66025.2344 | 8547.9819 | 59980.8984 | 72069.5703 |
| Separate | HRelu | ORelu | 1.0000 | 64759.4023 | 64759.4023 |  | 64759.4023 | 64759.4023 |
| Shared | SRelu | SRelu | 11.0000 | 57986.2424 | 64701.1953 | 17920.3422 | 13983.0527 | 75830.6641 |
| Shared | SIdentity | SIdentity | 62.0000 | 59263.6644 | 63978.1133 | 16089.3069 | 160.2534 | 80004.3203 |
| Separate | HTanh | ORelu | 1.0000 | 37552.4961 | 37552.4961 |  | 37552.4961 | 37552.4961 |

## Best Configurations

| search_index | mode | hidden_activation | output_activation | fitness |
| --- | --- | --- | --- | --- |
| 103.0000 | Shared | STanh | STanh | 84519.4922 |
| 156.0000 | Separate | HTanh | OTanh | 83630.3594 |
| 23.0000 | Shared | STanh | STanh | 81850.1719 |
| 6.0000 | Shared | STanh | STanh | 81837.0547 |
| 101.0000 | Shared | STanh | STanh | 80891.8750 |
| 196.0000 | Separate | HIdentity | OTanh | 80720.7422 |
| 37.0000 | Separate | HIdentity | OTanh | 80662.3047 |
| 3.0000 | Shared | STanh | STanh | 80562.5938 |
| 5.0000 | Separate | HIdentity | OIdentity | 80477.1641 |
| 56.0000 | Shared | STanh | STanh | 80447.8984 |

## Search-Order Check

| mode | spearman_search_index_vs_fitness | p_value | count |
| --- | --- | --- | --- |
| Separate | -0.1536 | 0.2770 | 52.0000 |
| Shared | -0.3640 | 0.0000 | 148.0000 |

## Adjusted Mode Model

| term | estimate | std_error_hc3 | ci_95_low | ci_95_high | p_value | model_r_squared | n |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C(mode)[T.Shared] | -3616.9819 | 1764.4617 | -7075.2634 | -158.7005 | 0.0404 | 0.5588 | 200.0000 |

## Plots

![branch_fitness_distribution.png](branch_fitness_distribution.png)
![activation_pair_medians.png](activation_pair_medians.png)
![fitness_over_search.png](fitness_over_search.png)
![adjusted_parameter_importance.png](adjusted_parameter_importance.png)

## Interpretation Limits

- Multiple configurations share neither identical numeric controls nor identical activation options across branches.
- BRISE selected later configurations using results from earlier ones, violating independent random-sample assumptions.
- Each configuration has one recorded task, so within-configuration stochastic uncertainty cannot be estimated.
- P-values and confidence intervals describe this observed search sample and should not be read as proof that hierarchy alone caused the difference.
