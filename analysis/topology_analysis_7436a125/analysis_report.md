# Hierarchical Topology Analysis

Source: `/Users/malte/Documents/Uni/SoSe26/NeuroEvolution/BRISE2/main_node/Results/exp_neuroevolution_hie_topology_7436a125b08b52a278247f3bd95a6d665dc3db3c.yaml`  
Measured configurations: **200**. Fitness is treated as **higher is better**.

## Main Insights

- Fixed has median fitness 75950.6; Random has median fitness 72050.2.
- The raw branch comparison gives P(Fixed > Random)=0.631 with a two-sided Mann-Whitney p=0.002135.
- The best configuration is Fixed with effective topology parameter 16 and fitness 85726.2.
- After linear adjustment for the topology parameter and other sampled numeric controls, Random's coefficient relative to Fixed is -1895.1 (95% CI -3272.6 to -517.6, p=0.007008).
- 139 proposed branch values were fractional and were truncated by the worker before Unity execution. Analyses involving the topology parameter use that effective integer.
- For Random, the topology parameter is a maximum initialization bound, not the realized number of initial connections for each network.
- This was an adaptive optimization, not a randomized controlled comparison. Results are associational and jointly confounded by the other tuned parameters and evaluation order.

## Branch Summary

| mode | count | mean | median | std | minimum | maximum |
| --- | --- | --- | --- | --- | --- | --- |
| Fixed | 128.0000 | 74262.2790 | 75950.5977 | 7089.0922 | 35561.6328 | 85726.1953 |
| Random | 72.0000 | 71222.2648 | 72050.1680 | 7168.3464 | 56964.7383 | 83401.5781 |

## Raw Branch Comparison

| contrast | estimate | ci_95_low | ci_95_high | p_value |
| --- | --- | --- | --- | --- |
| Fixed - Random mean | 3040.0142 | 1005.4793 | 5077.6058 |  |
| Fixed - Random median | 3900.4297 | 617.0742 | 6943.1172 |  |
| P(Fixed > Random), Mann-Whitney | 0.6310 |  |  | 0.0021 |

## Effective Parameter Summary

| mode | effective_topology_parameter | count | mean | median | std | minimum | maximum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Random | 19.0000 | 4.0000 | 78197.5000 | 79428.4570 | 4308.2212 | 72081.1016 | 81851.9844 |
| Fixed | 11.0000 | 9.0000 | 76581.3976 | 78493.9609 | 5641.9472 | 65393.2812 | 83322.1250 |
| Fixed | 15.0000 | 7.0000 | 77287.1719 | 78141.9609 | 3454.8251 | 69762.8516 | 80290.7734 |
| Fixed | 18.0000 | 5.0000 | 78379.6812 | 77900.0469 | 4203.6916 | 72960.3828 | 84381.1172 |
| Random | 18.0000 | 6.0000 | 78685.3945 | 77829.6758 | 2771.8563 | 76218.6953 | 83401.5781 |
| Fixed | 6.0000 | 5.0000 | 74927.6078 | 77245.1797 | 6427.0292 | 63659.0234 | 79136.2188 |
| Fixed | 17.0000 | 10.0000 | 74286.1504 | 77137.8555 | 9489.6630 | 50052.7148 | 81434.2734 |
| Random | 10.0000 | 3.0000 | 76347.1250 | 76857.6328 | 2485.7538 | 73645.7500 | 78537.9922 |
| Fixed | 16.0000 | 5.0000 | 76638.7156 | 76788.8984 | 6757.4582 | 67658.3672 | 85726.1953 |
| Fixed | 14.0000 | 7.0000 | 75866.9738 | 76783.2500 | 5183.2852 | 64751.8164 | 81014.3516 |
| Fixed | 3.0000 | 9.0000 | 74791.4957 | 76673.4453 | 5241.5974 | 64684.0391 | 83415.0859 |
| Fixed | 13.0000 | 3.0000 | 76525.5495 | 76481.6406 | 4059.6351 | 72488.0469 | 80606.9609 |
| Random | 15.0000 | 3.0000 | 76622.5156 | 76226.6250 | 4813.4524 | 72019.2344 | 81621.6875 |
| Fixed | 12.0000 | 4.0000 | 76106.8418 | 76204.5664 | 410.4401 | 75565.5859 | 76452.6484 |
| Fixed | 5.0000 | 5.0000 | 76159.2828 | 76099.0312 | 4606.5079 | 69740.3828 | 82653.0078 |
| Fixed | 8.0000 | 9.0000 | 72610.3967 | 76001.8672 | 8730.7623 | 56248.2852 | 81758.7422 |
| Fixed | 9.0000 | 9.0000 | 75658.7057 | 75870.2734 | 4650.4836 | 68733.7891 | 81128.8438 |
| Random | 17.0000 | 5.0000 | 72601.6047 | 75768.3750 | 7475.1806 | 61223.1016 | 78569.8438 |
| Random | 13.0000 | 6.0000 | 70969.3444 | 75617.4922 | 9555.1214 | 57010.3594 | 80367.1719 |
| Fixed | 19.0000 | 8.0000 | 75296.0029 | 75190.4453 | 4781.6181 | 69250.6016 | 84434.4766 |
| Fixed | 10.0000 | 7.0000 | 76140.2411 | 74628.1953 | 4255.2581 | 70496.0078 | 83104.3281 |
| Random | 12.0000 | 7.0000 | 73616.2087 | 74550.4766 | 7570.2837 | 61867.7539 | 81881.6016 |
| Random | 14.0000 | 3.0000 | 71189.2865 | 74116.5000 | 8565.6976 | 61543.7031 | 77907.6562 |
| Fixed | 7.0000 | 8.0000 | 74943.7480 | 73992.0156 | 5381.8066 | 67138.9531 | 83617.8125 |
| Random | 16.0000 | 4.0000 | 73830.5078 | 73616.0703 | 6150.6767 | 67524.5547 | 80565.3359 |
| Random | 11.0000 | 3.0000 | 73175.9609 | 73031.1953 | 467.6723 | 72797.7891 | 73698.8984 |
| Fixed | 4.0000 | 6.0000 | 69095.9382 | 73018.6445 | 9032.2834 | 51225.2148 | 74970.1172 |
| Random | 6.0000 | 5.0000 | 69577.5703 | 69880.9062 | 5069.8825 | 64367.3438 | 77240.8438 |
| Random | 3.0000 | 2.0000 | 68062.6133 | 68062.6133 | 289.6873 | 67857.7734 | 68267.4531 |
| Random | 2.0000 | 3.0000 | 66763.4062 | 68003.4062 | 5389.8971 | 60861.5703 | 71425.2422 |
| Random | 8.0000 | 4.0000 | 66586.9219 | 67921.1875 | 4750.9758 | 59921.6641 | 70583.6484 |
| Random | 9.0000 | 3.0000 | 64959.2513 | 67680.6328 | 5775.0749 | 58326.2695 | 68870.8516 |
| Random | 4.0000 | 4.0000 | 66293.6416 | 67346.7227 | 3725.2954 | 61011.6367 | 69469.4844 |
| Fixed | 2.0000 | 12.0000 | 64987.2874 | 67081.6094 | 9994.9189 | 35561.6328 | 77357.8438 |
| Random | 5.0000 | 3.0000 | 67100.2878 | 63576.8125 | 7445.6729 | 62070.3477 | 75653.7031 |
| Random | 7.0000 | 4.0000 | 59908.0713 | 59628.2695 | 2731.1880 | 56964.7383 | 63411.0078 |

## Parameter Trends

| mode | spearman_parameter_vs_fitness | p_value | count |
| --- | --- | --- | --- |
| Fixed | 0.3245 | 0.0002 | 128.0000 |
| Random | 0.5610 | 0.0000 | 72.0000 |

## Best Configurations

| search_index | mode | proposed_topology_parameter | effective_topology_parameter | fitness |
| --- | --- | --- | --- | --- |
| 168.0000 | Fixed | 16.0000 | 16.0000 | 85726.1953 |
| 128.0000 | Fixed | 19.4653 | 19.0000 | 84434.4766 |
| 151.0000 | Fixed | 18.0000 | 18.0000 | 84381.1172 |
| 157.0000 | Fixed | 7.4199 | 7.0000 | 83617.8125 |
| 178.0000 | Fixed | 3.0000 | 3.0000 | 83415.0859 |
| 148.0000 | Random | 18.5258 | 18.0000 | 83401.5781 |
| 182.0000 | Fixed | 11.1067 | 11.0000 | 83322.1250 |
| 105.0000 | Fixed | 10.0000 | 10.0000 | 83104.3281 |
| 199.0000 | Fixed | 5.6716 | 5.0000 | 82653.0078 |
| 94.0000 | Random | 12.0000 | 12.0000 | 81881.6016 |

## Search-Order Check

| mode | spearman_search_index_vs_fitness | p_value | count |
| --- | --- | --- | --- |
| Fixed | 0.2453 | 0.0053 | 128.0000 |
| Random | 0.3061 | 0.0089 | 72.0000 |

## Adjusted Strategy Model

| term | estimate | std_error_hc3 | ci_95_low | ci_95_high | p_value | model_r_squared | n |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C(mode)[T.Random] | -1895.0996 | 702.8150 | -3272.5916 | -517.6075 | 0.0070 | 0.6051 | 200.0000 |

## Plots

![branch_fitness_distribution.png](branch_fitness_distribution.png)
![topology_parameter_vs_fitness.png](topology_parameter_vs_fitness.png)
![fitness_over_search.png](fitness_over_search.png)
![adjusted_parameter_importance.png](adjusted_parameter_importance.png)

## Interpretation Limits

- Fixed count and Random maximum bound are related configuration parameters, but they do not describe identical network distributions.
- The report does not record each randomly initialized network's realized connection count.
- BRISE selected later configurations based on earlier results, so observations are not an independent random sample.
- Each configuration has one recorded task; within-configuration stochastic uncertainty cannot be estimated.
- Confidence intervals and p-values describe this search sample and do not establish a causal topology-strategy effect.
