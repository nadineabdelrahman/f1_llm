# Formula 1 Podium Prediction — Analytical Report

Generated from the attached dataset: /kaggle/input/datasets/rohanrao/formula-1-world-championship-1950-2020

Prediction cutoff: after qualifying and before race start. Target: positionOrder <= 3.

Train 2014-2020; validation 2021-2022; test 2023-2024. Primary metric AP; secondary F1.

NN: 32/16 ReLU layers, Adam, L2=.01, validation early stopping; restored epoch 23.

## Cleaning outcome

Removed 91 shared-drive rows; all 14 primary-key and 23 foreign-key checks passed. Missing values are retained for train-only imputation, not replaced using the whole dataset. Dates and durations are semantically typed; figure compares missingness and grid distributions.

## Answer 1: circuit conversion

Grid / Before 2014: Circuit de Nevers Magny-Cours 80.6% (29/36); Istanbul Park 78.6% (11/14); Dijon-Prenois 75.0% (9/12). Grid / 2014-2024: Suzuka Circuit 88.9% (16/18); Yas Marina Circuit 86.4% (19/22); Circuit de Monaco 85.0% (17/20). Qualifying / Before 2014: Circuit de Nevers Magny-Cours 88.9% (16/18); Istanbul Park 78.6% (11/14); Suzuka Circuit 76.9% (20/26). Qualifying / 2014-2024: Suzuka Circuit 88.9% (16/18); Circuit de Monaco 85.0% (17/20); Circuit de Barcelona-Catalunya 81.8% (18/22). Among 16 circuits observed in both eras, 15 have different relative ranks (ties use average ranks). These are descriptive rates, sensitive to sample size and qualifying coverage. Qualifying rank differs from final grid because of penalties and race-weekend rules.

## Answer 2: home association

Using the same pooled grid-stratum weights, home podium rate is 13.01% and away rate is 13.55% (difference -0.53 percentage points). Within-stratum differences: 1-2: -6.18 pp, 3-5: +3.42 pp, 6-10: -2.16 pp, 11-15: +0.22 pp, 16-20: -0.26 pp, 21+: +0.42 pp. 0 rows with unmapped single-nationality labels were excluded. 4 dual-nationality rows were intentionally excluded rather than forcing them into one home country. Nationality is only a proxy for home country. This is an association, not evidence of a causal home advantage. Broad grid groups retain residual confounding; small home groups are unstable.

## Answer 3: mechanical reliability

2014-2021: Caterham: 23.5% (8/34); Lotus F1: 17.3% (13/75); Toro Rosso: 16.1% (39/242). 2022-2024: Alfa Romeo: 11.4% (10/88); Alpine F1 Team: 11.0% (15/136); AlphaTauri: 6.8% (6/88). Exact status labels define mechanical failures; unclassified/ambiguous labels are excluded from the numerator. Small constructor samples and team renamings limit comparisons.

## Feature selection evidence

Training-only correlations and box plots above test the competitiveness/form hypotheses. The strongest absolute numeric correlations are driver_points_last5 (+0.623), constructor_podium_last5 (+0.621), driver_podium_last5 (+0.610), driver_finish_last5 (-0.529), qualifying_position (-0.521). These coefficients retain their signs; features are ranked by absolute magnitude. All groups are retained initially; validation ablations below measure their incremental contribution. Test data were not used to choose the features.

## Model comparison

The validation-selected model is Random forest, with validation AP 0.7174 and threshold 0.3963. The training/validation/test table gives ROC-AUC, both PR-AUC conventions, F1, precision and recall. NN epoch selection and model selection use the same validation seasons, so selection optimism remains; the later test seasons provide the final independent performance estimate.

## Ablation interpretation

Removing identity produces the largest validation AP drop (+0.0103) for logistic regression. All groups and negative/zero changes are shown. Redundant grid/qualifying and form/standings features can mask individual group contributions; this experiment does not claim the same ordering for every model.

## Preprocessing sensitivity

impute_scale: AP 0.7159 (change +0.0000); clip_impute_scale: AP 0.7199 (change +0.0041); impute_clip_scale: AP 0.7195 (change +0.0036). Orders are legitimate and train-fitted. Similar scores imply these clipping/order choices add little here; different scores reflect changed distributions and are not automatically transferable to other seasons.

## Permutation interpretation

Largest validation AP decreases: grid (+0.0473), qualifying_position (+0.0402), driverId_category (+0.0105), constructorId_category (+0.0093), circuit_prior_podium_rate (+0.0084). Positive values mean the model relied on these features for ranking; small/negative values can reflect noise or redundant predictors. These are not causal estimates.

## SHAP interpretation

Top global attributions: grid, qualifying_position, driver_points_last5, constructor_standing_position, driver_podium_last5. Selected validation prediction: 0.6754; training-background probability: 0.2470. Additivity passed. Mean absolute difference with a second seed: 0.0009. Positive contributions raise predicted probability; negative contributions lower it. They are not causal effects. Category colors reflect arbitrary display codes, not an ordinal scale.

## Local surrogate fidelity

LIME weighted neighborhood R²=0.661; classifier probability=0.6754; surrogate prediction=0.4924. Positive conditions support the podium class locally; negative conditions oppose it. Low fidelity limits interpretation. These are local associations, not causal effects.

## Inference demonstration

Both complete and partially missing inputs produced finite probabilities. The second example removes qualifying/history values and uses an unseen driver category. Inputs require the same leakage-safe definitions as training; severely incomplete records may give unreliable probabilities.

## Known limitations

Historical qualifying coverage changes; 2024 can be incomplete depending on dataset version. The model uses 2014-2024 with sequentially updated histories, but regulations and constructors change. Shared-drive deduplication and retrospective entrant lists are source limitations. Nationality labels are stripped of leading and trailing whitespace before mapping. Dual-nationality labels are not forced into one country: Q2 excludes those rows, while the predictive model treats home_race as missing for them. Nationality remains only a proxy for home country. Failure labels are conservative and constructor renamings remain separate. Grid-stratified home comparisons retain driver/team/era confounding. Validation is reused for tuning, thresholds and early stopping, so its scores may be optimistic. Test seasons are not used for selection. Permutation importance, SHAP and local surrogates explain associations, not causes. Monte Carlo SHAP has sampling uncertainty and can create unrealistic correlated-feature combinations. Probabilities are independent across drivers and not guaranteed calibrated.

## Data split

```

     split  rows  races  podium_rate first_date  last_date
     Train  2827    138     0.146445 2014-03-16 2020-12-13
Validation   880     44     0.150000 2021-03-28 2022-11-20
      Test   919     46     0.150163 2023-03-05 2024-12-08

```

## Key audit

```

                Table            Primary_Key  Duplicate_PKs  Null_PKs
             circuits              circuitId              0         0
         constructors          constructorId              0         0
  constructor_results   constructorResultsId              0         0
constructor_standings constructorStandingsId              0         0
              drivers               driverId              0         0
     driver_standings      driverStandingsId              0         0
                races                 raceId              0         0
              results               resultId              0         0
           qualifying              qualifyId              0         0
            lap_times  raceId, driverId, lap              0         0
            pit_stops raceId, driverId, stop              0         0
       sprint_results               resultId              0         0
              seasons                   year              0         0
               status               statusId              0         0

```

## Foreign keys

```

                        Foreign_Key                 References  Null_Values  Invalid_Values
                    races.circuitId         circuits.circuitId            0               0
                         races.year               seasons.year            0               0
                     results.raceId               races.raceId            0               0
                   results.driverId           drivers.driverId            0               0
                  qualifying.raceId               races.raceId            0               0
                qualifying.driverId           drivers.driverId            0               0
                   lap_times.raceId               races.raceId            0               0
                 lap_times.driverId           drivers.driverId            0               0
                   pit_stops.raceId               races.raceId            0               0
                 pit_stops.driverId           drivers.driverId            0               0
            driver_standings.raceId               races.raceId            0               0
          driver_standings.driverId           drivers.driverId            0               0
              sprint_results.raceId               races.raceId            0               0
            sprint_results.driverId           drivers.driverId            0               0
              results.constructorId constructors.constructorId            0               0
           qualifying.constructorId constructors.constructorId            0               0
  constructor_results.constructorId constructors.constructorId            0               0
constructor_standings.constructorId constructors.constructorId            0               0
       sprint_results.constructorId constructors.constructorId            0               0
         constructor_results.raceId               races.raceId            0               0
       constructor_standings.raceId               races.raceId            0               0
                   results.statusId            status.statusId            0               0
            sprint_results.statusId            status.statusId            0               0

```

## Feature dictionary

```

           group                                                                                                                                                      features                                                                                                                                              justification
            grid                                                                                                                                        grid, grid_nonstandard                                                                                 Actual pre-start rank and non-standard start flag describe track position.
      qualifying                                                                                                                          qualifying_position, q1_relative_gap                                               Qualifying rank and same-session Q1 gap describe single-lap competitiveness; Q1 is comparable within a race.
     driver_form                                                                            driver_podium_last5, driver_finish_last5, driver_points_last5, driver_prior_starts Previous five recorded entries summarize recent outcomes; driver_prior_starts is a historical feature name counting prior entries, including non-starters.
constructor_form                                                                                                                                      constructor_podium_last5                                                         Previous five race-level team outcomes summarize current competitiveness without teammate leakage.
       standings driver_standing_points, driver_standing_position, driver_standing_wins, constructor_standing_points, constructor_standing_position, constructor_standing_wins                                                           Strictly previous same-season snapshots describe championship form, without current-race points.
 circuit_history                                                                                                                                     circuit_prior_podium_rate                                                                        Only prior appearances measure driver–circuit experience; missing for first visits.
         context                                                                                                                                         age, home_race, round                                               Age, round, and home indicator are known before the race; weak correlations do not establish causal effects.
        identity                                                                                                 driverId_category, constructorId_category, circuitId_category                                                 One-hot driver/team/circuit identities can learn stable differences; unseen categories are handled safely.

```

## Model comparison

```

                 model      split  threshold  ROC_AUC  PR_AUC_AP  PR_AUC_trapezoid       F1  Precision   Recall
   Logistic regression      Train   0.264878 0.946920   0.734246          0.733037 0.704453   0.606272 0.840580
   Logistic regression Validation   0.264878 0.942878   0.715855          0.713777 0.708861   0.608696 0.848485
   Logistic regression       Test   0.264878 0.922600   0.691760          0.690325 0.652568   0.559585 0.782609
         Random forest      Train   0.396303 0.968672   0.843585          0.843374 0.763761   0.727074 0.804348
         Random forest Validation   0.396303 0.940630   0.717434          0.715949 0.704626   0.664430 0.750000
         Random forest       Test   0.396303 0.929392   0.696707          0.694952 0.655172   0.625000 0.688406
Shallow neural network      Train   0.298077 0.963442   0.805388          0.805020 0.742798   0.646953 0.871981
Shallow neural network Validation   0.298077 0.941703   0.706651          0.704775 0.713826   0.620112 0.840909
Shallow neural network       Test   0.298077 0.918341   0.649387          0.647290 0.629412   0.529703 0.775362

```

## Hyperparameter trials

```

             family          setting  validation_AP
Logistic regression            C=0.1       0.715855
Logistic regression            C=1.0       0.712804
      Random forest depth=12, leaf=3       0.701925
      Random forest depth=12, leaf=8       0.717434

```

## Feature-group ablation

```

       removed_group  ROC_AUC  PR_AUC_AP  PR_AUC_trapezoid       F1  Precision   Recall   AP_drop
None (full baseline) 0.942878   0.715855          0.713777 0.708861   0.608696 0.848485  0.000000
                grid 0.940326   0.706111          0.703837 0.702875   0.607735 0.833333  0.009743
          qualifying 0.939728   0.707737          0.705885 0.708861   0.608696 0.848485  0.008118
         driver_form 0.943617   0.721526          0.719411 0.705167   0.588832 0.878788 -0.005672
    constructor_form 0.942989   0.719988          0.718232 0.710345   0.651899 0.780303 -0.004133
           standings 0.940427   0.707683          0.705673 0.712871   0.631579 0.818182  0.008172
     circuit_history 0.942736   0.717684          0.715658 0.708464   0.604278 0.856061 -0.001829
             context 0.941966   0.719128          0.717430 0.714286   0.648148 0.795455 -0.003273
            identity 0.941106   0.705517          0.703104 0.716049   0.604167 0.878788  0.010338

```

## Preprocessing-order experiments

```

            order  ROC_AUC  PR_AUC_AP  PR_AUC_trapezoid       F1  Precision   Recall  AP_change_from_baseline
     impute_scale 0.942878   0.715855          0.713777 0.708861   0.608696 0.848485                 0.000000
clip_impute_scale 0.942422   0.719908          0.718169 0.708861   0.608696 0.848485                 0.004054
impute_clip_scale 0.942422   0.719490          0.717735 0.708861   0.608696 0.848485                 0.003635

```

## Permutation importance

```

                      feature  AP_decrease      std
                         grid     0.047338 0.018897
          qualifying_position     0.040157 0.028485
            driverId_category     0.010484 0.005889
       constructorId_category     0.009306 0.009202
    circuit_prior_podium_rate     0.008443 0.003778
     constructor_podium_last5     0.007701 0.008687
     driver_standing_position     0.006658 0.009930
          driver_points_last5     0.003927 0.015991
           circuitId_category     0.002098 0.001812
             grid_nonstandard     0.000000 0.000000
                    home_race     0.000000 0.000000
    constructor_standing_wins    -0.000154 0.007660
          driver_podium_last5    -0.001547 0.009713
                        round    -0.001891 0.004254
          driver_finish_last5    -0.001917 0.006896
                          age    -0.002202 0.001533
          driver_prior_starts    -0.003204 0.004733
              q1_relative_gap    -0.004010 0.003542
  constructor_standing_points    -0.004684 0.004371
constructor_standing_position    -0.005372 0.015086
       driver_standing_points    -0.007023 0.002980
         driver_standing_wins    -0.011023 0.007178

```

## Global SHAP

```

                      feature  mean_absolute_SHAP
                         grid            0.048326
          qualifying_position            0.046800
          driver_points_last5            0.024514
constructor_standing_position            0.020470
          driver_podium_last5            0.018422
     constructor_podium_last5            0.014489
       constructorId_category            0.013424
     driver_standing_position            0.013349
              q1_relative_gap            0.011313
          driver_finish_last5            0.011049
    constructor_standing_wins            0.010336
       driver_standing_points            0.009882
         driver_standing_wins            0.007991
            driverId_category            0.005995
  constructor_standing_points            0.005758
    circuit_prior_podium_rate            0.003298
          driver_prior_starts            0.003014
                        round            0.002330
                          age            0.001688
           circuitId_category            0.000829
                    home_race            0.000001
             grid_nonstandard            0.000000

```

## Local SHAP

```

                      feature      value      SHAP
                         grid        2.0  0.090325
             grid_nonstandard          0  0.000000
          qualifying_position        2.0  0.086219
              q1_relative_gap   0.003457  0.015683
          driver_podium_last5        0.8  0.032159
          driver_finish_last5        5.0  0.023466
          driver_points_last5       17.2  0.041496
          driver_prior_starts        122  0.009361
     constructor_podium_last5        0.4  0.022565
       driver_standing_points       61.0  0.004630
     driver_standing_position        2.0  0.026982
         driver_standing_wins        1.0  0.011256
  constructor_standing_points       83.0  0.003597
constructor_standing_position        2.0  0.033613
    constructor_standing_wins        1.0  0.009765
    circuit_prior_podium_rate   0.666667  0.008916
                          age  23.605749  0.003101
                    home_race        0.0  0.000000
                        round          4  0.005919
            driverId_category        830  0.003769
       constructorId_category          9 -0.004655
           circuitId_category          4  0.000255

```

## Local surrogate

```

                                           term  coefficient
                    qualifying_position <= 6.00     0.087960
                                   grid <= 6.00     0.076898
                     driver_points_last5 > 7.80     0.052954
                     driver_podium_last5 > 0.20     0.043066
          constructor_standing_position <= 3.00     0.041721
                constructor_podium_last5 > 0.20     0.034251
                 driver_standing_points > 57.00     0.033684
                    driver_finish_last5 <= 7.40     0.029020
               constructor_standing_wins > 0.00     0.026408
  constructor_standing_wins_is_missing=observed    -0.023555
                    driver_standing_wins > 0.00     0.022058
constructor_standing_points_is_missing=observed     0.021432

```

## Inference examples

```

                            example  podium_probability  predicted_podium  threshold         model
Complete observed validation record            0.848180              True   0.396303 Random forest
  Partially missing / unseen driver            0.537961              True   0.396303 Random forest

```

## Q1 full rates

```

        Era                               circuit  Entries  Podiums       Rate     Source  Rank
  2014-2024        Albert Park Grand Prix Circuit       18       13  72.222222       Grid  23.0
  2014-2024         Autodromo Enzo e Dino Ferrari        8        6  75.000000       Grid  18.0
  2014-2024  Autodromo Internazionale del Mugello        2        2 100.000000       Grid   1.0
  2014-2024          Autodromo Nazionale di Monza       22       16  72.727273       Grid  22.0
  2014-2024          Autódromo Hermanos Rodríguez       18       11  61.111111       Grid  28.0
  2014-2024    Autódromo Internacional do Algarve        4        4 100.000000       Grid   1.0
  2014-2024            Autódromo José Carlos Pace       19       15  78.947368       Grid  15.0
  2014-2024         Bahrain International Circuit       24       16  66.666667       Grid  25.0
  2014-2024                     Baku City Circuit       16       10  62.500000       Grid  26.0
  2014-2024             Circuit Gilles Villeneuve       18       14  77.777778       Grid  17.0
  2014-2024                Circuit Park Zandvoort        8        7  87.500000       Grid   6.0
  2014-2024                   Circuit Paul Ricard        8        6  75.000000       Grid  18.0
  2014-2024        Circuit de Barcelona-Catalunya       22       18  81.818182       Grid  11.0
  2014-2024                     Circuit de Monaco       20       17  85.000000       Grid  10.0
  2014-2024          Circuit de Spa-Francorchamps       22       18  81.818182       Grid  11.0
  2014-2024               Circuit of the Americas       20       16  80.000000       Grid  14.0
  2014-2024                        Hockenheimring        8        5  62.500000       Grid  26.0
  2014-2024                           Hungaroring       22       13  59.090909       Grid  29.0
  2014-2024                         Istanbul Park        4        2  50.000000       Grid  30.0
  2014-2024               Jeddah Corniche Circuit        8        7  87.500000       Grid   6.0
  2014-2024        Las Vegas Strip Street Circuit        4        4 100.000000       Grid   1.0
  2014-2024          Losail International Circuit        6        3  50.000000       Grid  30.0
  2014-2024             Marina Bay Street Circuit       18       13  72.222222       Grid  23.0
  2014-2024         Miami International Autodrome        6        6 100.000000       Grid   1.0
  2014-2024                           Nürburgring        2        1  50.000000       Grid  30.0
  2014-2024                         Red Bull Ring       26       19  73.076923       Grid  21.0
  2014-2024          Sepang International Circuit        7        6  85.714286       Grid   9.0
  2014-2024        Shanghai International Circuit       14       11  78.571429       Grid  16.0
  2014-2024                   Silverstone Circuit       24       18  75.000000       Grid  18.0
  2014-2024                        Sochi Autodrom       16       13  81.250000       Grid  13.0
  2014-2024                        Suzuka Circuit       18       16  88.888889       Grid   5.0
  2014-2024                    Yas Marina Circuit       22       19  86.363636       Grid   8.0
Before 2014                                  AVUS        2        1  50.000000       Grid  41.0
Before 2014               Adelaide Street Circuit       22       10  45.454545       Grid  56.0
Before 2014                              Ain Diab        2        2 100.000000       Grid   1.0
Before 2014                               Aintree       10        7  70.000000       Grid  10.0
Before 2014        Albert Park Grand Prix Circuit       36       20  55.555556       Grid  35.0
Before 2014         Autodromo Enzo e Dino Ferrari       54       32  59.259259       Grid  29.0
Before 2014          Autodromo Nazionale di Monza      128       60  46.875000       Grid  55.0
Before 2014          Autódromo Hermanos Rodríguez       30       18  60.000000       Grid  25.0
Before 2014 Autódromo Internacional Nelson Piquet       20        7  35.000000       Grid  63.0
Before 2014            Autódromo José Carlos Pace       62       37  59.677419       Grid  28.0
Before 2014         Autódromo Juan y Oscar Gálvez       40       18  45.000000       Grid  58.0
Before 2014                  Autódromo do Estoril       26       17  65.384615       Grid  17.0
Before 2014         Bahrain International Circuit       18       12  66.666667       Grid  15.0
Before 2014                          Brands Hatch       28       11  39.285714       Grid  62.0
Before 2014           Buddh International Circuit        6        5  83.333333       Grid   5.0
Before 2014                       Charade Circuit        8        4  50.000000       Grid  41.0
Before 2014                    Circuit Bremgarten       10        7  70.000000       Grid  10.0
Before 2014             Circuit Gilles Villeneuve       68       36  52.941176       Grid  38.0
Before 2014                Circuit Mont-Tremblant        4        1  25.000000       Grid  65.0
Before 2014                Circuit Park Zandvoort       60       35  58.333333       Grid  30.0
Before 2014                   Circuit Paul Ricard       28       16  57.142857       Grid  32.0
Before 2014        Circuit de Barcelona-Catalunya       46       30  65.217391       Grid  18.0
Before 2014                     Circuit de Monaco      120       59  49.166667       Grid  53.0
Before 2014         Circuit de Nevers Magny-Cours       36       29  80.555556       Grid   6.0
Before 2014                  Circuit de Pedralbes        4        2  50.000000       Grid  41.0
Before 2014          Circuit de Spa-Francorchamps       91       49  53.846154       Grid  37.0
Before 2014               Circuit of the Americas        4        4 100.000000       Grid   1.0
Before 2014                  Circuito da Boavista        4        2  50.000000       Grid  41.0
Before 2014                     Circuito de Jerez       14        9  64.285714       Grid  20.0
Before 2014                Detroit Street Circuit       14        4  28.571429       Grid  64.0
Before 2014                         Dijon-Prenois       12        9  75.000000       Grid   8.0
Before 2014                        Donington Park        2        2 100.000000       Grid   1.0
Before 2014                             Fair Park        2        1  50.000000       Grid  41.0
Before 2014                         Fuji Speedway        8        5  62.500000       Grid  21.0
Before 2014                        Hockenheimring       66       40  60.606061       Grid  24.0
Before 2014                           Hungaroring       56       38  67.857143       Grid  14.0
Before 2014           Indianapolis Motor Speedway       39       19  48.717949       Grid  54.0
Before 2014                         Istanbul Park       14       11  78.571429       Grid   7.0
Before 2014                                Jarama       18        9  50.000000       Grid  41.0
Before 2014          Korean International Circuit        8        5  62.500000       Grid  21.0
Before 2014                               Kyalami       40       17  42.500000       Grid  60.0
Before 2014              Las Vegas Street Circuit        4        1  25.000000       Grid  65.0
Before 2014                               Le Mans        2        1  50.000000       Grid  41.0
Before 2014                            Long Beach       16       10  62.500000       Grid  21.0
Before 2014             Marina Bay Street Circuit       12        7  58.333333       Grid  30.0
Before 2014                 Monsanto Park Circuit        2        1  50.000000       Grid  41.0
Before 2014                              Montjuïc        8        1  12.500000       Grid  67.0
Before 2014         Mosport International Raceway       16        7  43.750000       Grid  59.0
Before 2014                      Nivelles-Baulers        4        2  50.000000       Grid  41.0
Before 2014                           Nürburgring       79       45  56.962025       Grid  33.0
Before 2014         Okayama International Circuit        4        3  75.000000       Grid   8.0
Before 2014                       Pescara Circuit        2        2 100.000000       Grid   1.0
Before 2014                Phoenix street circuit        6        3  50.000000       Grid  41.0
Before 2014                 Prince George Circuit        6        4  66.666667       Grid  15.0
Before 2014                         Red Bull Ring       50       26  52.000000       Grid  39.0
Before 2014                           Reims-Gueux       22       10  45.454545       Grid  56.0
Before 2014       Riverside International Raceway        2        1  50.000000       Grid  41.0
Before 2014                     Rouen-Les-Essarts       10        5  50.000000       Grid  41.0
Before 2014                  Scandinavian Raceway       12        5  41.666667       Grid  61.0
Before 2014         Sebring International Raceway        2        0   0.000000       Grid  68.0
Before 2014          Sepang International Circuit       30       21  70.000000       Grid  10.0
Before 2014        Shanghai International Circuit       20       13  65.000000       Grid  19.0
Before 2014                   Silverstone Circuit       94       53  56.382979       Grid  34.0
Before 2014                        Suzuka Circuit       50       35  70.000000       Grid  10.0
Before 2014               Valencia Street Circuit       10        6  60.000000       Grid  25.0
Before 2014                          Watkins Glen       41       21  51.219512       Grid  40.0
Before 2014                    Yas Marina Circuit       10        6  60.000000       Grid  25.0
Before 2014                               Zeltweg        2        0   0.000000       Grid  68.0
Before 2014                                Zolder       20       11  55.000000       Grid  36.0
  2014-2024        Albert Park Grand Prix Circuit       18       13  72.222222 Qualifying  19.0
  2014-2024         Autodromo Enzo e Dino Ferrari        8        5  62.500000 Qualifying  27.0
  2014-2024  Autodromo Internazionale del Mugello        2        2 100.000000 Qualifying   1.0
  2014-2024          Autodromo Nazionale di Monza       22       16  72.727273 Qualifying  18.0
  2014-2024          Autódromo Hermanos Rodríguez       18       10  55.555556 Qualifying  30.0
  2014-2024    Autódromo Internacional do Algarve        4        4 100.000000 Qualifying   1.0
  2014-2024            Autódromo José Carlos Pace       20       13  65.000000 Qualifying  26.0
  2014-2024         Bahrain International Circuit       24       16  66.666667 Qualifying  24.0
  2014-2024                     Baku City Circuit       16       11  68.750000 Qualifying  23.0
  2014-2024             Circuit Gilles Villeneuve       18       13  72.222222 Qualifying  19.0
  2014-2024                Circuit Park Zandvoort        8        7  87.500000 Qualifying   5.0
  2014-2024                   Circuit Paul Ricard        8        6  75.000000 Qualifying  12.0
  2014-2024        Circuit de Barcelona-Catalunya       22       18  81.818182 Qualifying   7.0
  2014-2024                     Circuit de Monaco       20       17  85.000000 Qualifying   6.0
  2014-2024          Circuit de Spa-Francorchamps       22       18  81.818182 Qualifying   7.0
  2014-2024               Circuit of the Americas       20       15  75.000000 Qualifying  12.0
  2014-2024                        Hockenheimring        8        5  62.500000 Qualifying  27.0
  2014-2024                           Hungaroring       22       13  59.090909 Qualifying  29.0
  2014-2024                         Istanbul Park        4        1  25.000000 Qualifying  32.0
  2014-2024               Jeddah Corniche Circuit        8        6  75.000000 Qualifying  12.0
  2014-2024        Las Vegas Strip Street Circuit        4        3  75.000000 Qualifying  12.0
  2014-2024          Losail International Circuit        6        4  66.666667 Qualifying  24.0
  2014-2024             Marina Bay Street Circuit       18       13  72.222222 Qualifying  19.0
  2014-2024         Miami International Autodrome        6        6 100.000000 Qualifying   1.0
  2014-2024                           Nürburgring        2        1  50.000000 Qualifying  31.0
  2014-2024                         Red Bull Ring       26       18  69.230769 Qualifying  22.0
  2014-2024          Sepang International Circuit        8        6  75.000000 Qualifying  12.0
  2014-2024        Shanghai International Circuit       14       11  78.571429 Qualifying  11.0
  2014-2024                   Silverstone Circuit       24       18  75.000000 Qualifying  12.0
  2014-2024                        Sochi Autodrom       16       13  81.250000 Qualifying  10.0
  2014-2024                        Suzuka Circuit       18       16  88.888889 Qualifying   4.0
  2014-2024                    Yas Marina Circuit       22       18  81.818182 Qualifying   7.0
Before 2014               Adelaide Street Circuit        4        2  50.000000 Qualifying  29.0
Before 2014        Albert Park Grand Prix Circuit       32       17  53.125000 Qualifying  28.0
Before 2014         Autodromo Enzo e Dino Ferrari       20       13  65.000000 Qualifying  17.0
Before 2014          Autodromo Nazionale di Monza       26       17  65.384615 Qualifying  15.0
Before 2014            Autódromo José Carlos Pace       34       20  58.823529 Qualifying  23.0
Before 2014         Autódromo Juan y Oscar Gálvez        8        4  50.000000 Qualifying  29.0
Before 2014                  Autódromo do Estoril        4        3  75.000000 Qualifying   7.0
Before 2014         Bahrain International Circuit       18       12  66.666667 Qualifying  11.0
Before 2014           Buddh International Circuit        6        5  83.333333 Qualifying   4.0
Before 2014             Circuit Gilles Villeneuve       26       15  57.692308 Qualifying  25.0
Before 2014        Circuit de Barcelona-Catalunya       30       19  63.333333 Qualifying  19.0
Before 2014                     Circuit de Monaco       28       18  64.285714 Qualifying  18.0
Before 2014         Circuit de Nevers Magny-Cours       18       16  88.888889 Qualifying   3.0
Before 2014          Circuit de Spa-Francorchamps       24       13  54.166667 Qualifying  27.0
Before 2014               Circuit of the Americas        4        4 100.000000 Qualifying   1.0
Before 2014                     Circuito de Jerez        2        2 100.000000 Qualifying   1.0
Before 2014                         Fuji Speedway        4        2  50.000000 Qualifying  29.0
Before 2014                        Hockenheimring       22       15  68.181818 Qualifying  10.0
Before 2014                           Hungaroring       26       17  65.384615 Qualifying  15.0
Before 2014           Indianapolis Motor Speedway       12        8  66.666667 Qualifying  11.0
Before 2014                         Istanbul Park       14       11  78.571429 Qualifying   5.0
Before 2014          Korean International Circuit        8        5  62.500000 Qualifying  20.0
Before 2014             Marina Bay Street Circuit       12        7  58.333333 Qualifying  24.0
Before 2014                           Nürburgring       20       11  55.000000 Qualifying  26.0
Before 2014         Okayama International Circuit        4        3  75.000000 Qualifying   7.0
Before 2014                         Red Bull Ring        4        2  50.000000 Qualifying  29.0
Before 2014          Sepang International Circuit       24       16  66.666667 Qualifying  11.0
Before 2014        Shanghai International Circuit       20       14  70.000000 Qualifying   9.0
Before 2014                   Silverstone Circuit       32       21  65.625000 Qualifying  14.0
Before 2014                        Suzuka Circuit       26       20  76.923077 Qualifying   6.0
Before 2014               Valencia Street Circuit       10        6  60.000000 Qualifying  21.0
Before 2014                    Yas Marina Circuit       10        6  60.000000 Qualifying  21.0

```

## Q2 home/away rates

```

grid_group  home_race  Entries  Podiums  Podium_Rate Location
       1-2      False     2067     1246    60.280600     Away
       1-2       True      183       99    54.098361     Home
       3-5      False     3133     1091    34.822853     Away
       3-5       True      251       96    38.247012     Home
      6-10      False     5146      577    11.212592     Away
      6-10       True      475       43     9.052632     Home
     11-15      False     5125      152     2.965854     Away
     11-15       True      471       15     3.184713     Home
     16-20      False     4738       41     0.865344     Away
     16-20       True      496        3     0.604839     Home
       21+      False     2500       12     0.480000     Away
       21+       True      445        4     0.898876     Home

```

## Q3 failure rates

```

      Era    constructor  Race_Starts  Mechanical_Retirements  Mechanical_Retirement_Rate
2014-2021       Caterham           34                       8                   23.529412
2014-2021       Lotus F1           75                      13                   17.333333
2014-2021     Toro Rosso          242                      39                   16.115702
2014-2021        McLaren          318                      43                   13.522013
2014-2021        Renault          200                      27                   13.500000
2014-2021         Sauber          200                      22                   11.000000
2014-2021       Red Bull          319                      33                   10.344828
2014-2021     AlphaTauri           78                       8                   10.256410
2014-2021       Marussia           31                       3                    9.677419
2014-2021   Racing Point           76                       7                    9.210526
2014-2021   Haas F1 Team          241                      18                    7.468880
2014-2021       Williams          319                      22                    6.896552
2014-2021 Alpine F1 Team           44                       3                    6.818182
2014-2021 Manor Marussia           78                       5                    6.410256
2014-2021    Force India          199                      12                    6.030151
2014-2021        Ferrari          320                      16                    5.000000
2014-2021       Mercedes          320                      12                    3.750000
2014-2021     Alfa Romeo          120                       4                    3.333333
2014-2021   Aston Martin           44                       1                    2.272727
2022-2024     Alfa Romeo           88                      10                   11.363636
2022-2024 Alpine F1 Team          136                      15                   11.029412
2022-2024     AlphaTauri           88                       6                    6.818182
2022-2024        Ferrari          136                       8                    5.882353
2022-2024       Williams          134                       7                    5.223881
2022-2024   Haas F1 Team          135                       6                    4.444444
2022-2024       Mercedes          136                       6                    4.411765
2022-2024     RB F1 Team           48                       2                    4.166667
2022-2024        McLaren          136                       5                    3.676471
2022-2024       Red Bull          136                       5                    3.676471
2022-2024   Aston Martin          133                       4                    3.007519
2022-2024         Sauber           48                       1                    2.083333

```

## eda_06

![eda_06](eda_06.png)

## eda_08

![eda_08](eda_08.png)

## eda_15

![eda_15](eda_15.png)

## eda_17

![eda_17](eda_17.png)

## eda_19

![eda_19](eda_19.png)

## eda_21

![eda_21](eda_21.png)

## cleaning_before_after

![cleaning_before_after](cleaning_before_after.png)

## q1_front_row_conversion

![q1_front_row_conversion](q1_front_row_conversion.png)

## q2_home_advantage

![q2_home_advantage](q2_home_advantage.png)

## q3_mechanical_retirements

![q3_mechanical_retirements](q3_mechanical_retirements.png)

## feature_evidence_correlations

![feature_evidence_correlations](feature_evidence_correlations.png)

## feature_evidence_distributions

![feature_evidence_distributions](feature_evidence_distributions.png)

## feature_missingness

![feature_missingness](feature_missingness.png)

## preprocessing_effect

![preprocessing_effect](preprocessing_effect.png)

## neural_network_learning_curve

![neural_network_learning_curve](neural_network_learning_curve.png)

## test_model_evaluation

![test_model_evaluation](test_model_evaluation.png)

## feature_group_ablation

![feature_group_ablation](feature_group_ablation.png)

## preprocessing_order_comparison

![preprocessing_order_comparison](preprocessing_order_comparison.png)

## permutation_importance

![permutation_importance](permutation_importance.png)

## global_shap_bar

![global_shap_bar](global_shap_bar.png)

## global_shap

![global_shap](global_shap.png)

## local_shap_waterfall

![local_shap_waterfall](local_shap_waterfall.png)

## local_lime

![local_lime](local_lime.png)

## References

Project brief: Milestone 1: Formula 1 Podium Prediction Companion (provided PDF).

Dataset: https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020

Scikit-learn APIs: https://scikit-learn.org/stable/

SHAP: Lundberg & Lee (2017), A Unified Approach to Interpreting Model Predictions; official shap.PermutationExplainer.

LIME: Ribeiro, Singh & Guestrin (2016), Why Should I Trust You?; official lime.lime_tabular.LimeTabularExplainer.