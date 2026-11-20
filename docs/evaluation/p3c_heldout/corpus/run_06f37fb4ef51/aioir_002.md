# Research Report

## Question

Does degradation-aware prompting improve adverse-weather image restoration?

## Summary

This report states 12 eligible claim(s) selected from a claim ledger of 182 claim(s); 170 non-report claim(s) remain in the ledger and are not treated as report statements.

## Findings

1. Specifically, our proposed ADSM shows a performance gain of 0.37 dB over DehazeFormer [7] on RESIDE-6K dataset. _(evidence e_cc0e33301ec0; source All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model)_

2. Our approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset. _(evidence e_ba08d9228bfc; source All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model)_

3. The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage. _(evidence e_69ea5610932b; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

4. 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge- 60, and UCCS). _(evidence e_cbf9447959c7; source UniUIR: Considering Underwater Image Restoration as An All-in-One Learner)_

5. We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, re- spectively. _(evidence e_5ff597c5fcea; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

6. Given the consistent high-resolution nature of weather-degraded images and the exponential increase in computational demands from self-attention mechanism relative to the input feature resolution, we restrict cross-attention operations to the middle and decoder stages of noise estimating network. _(evidence e_f5a4cad035fa; source All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model)_

7. Tran- sWeather achieves signiﬁcant improvements across multi- ple test datasets over both All-in-One network as well as methods ﬁne-tuned for speciﬁc tasks. _(evidence e_c8bb7cbc399a; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

8. As shown in the fourth row (yellow dashed box), both HCLR-Net [12] and UniUIR correctly segment the occluded diver’s fins, while UniUIR yields superior visual quality. _(evidence e_ea59709a8dce; source UniUIR: Considering Underwater Image Restoration as An All-in-One Learner)_

9. Our UniUIR demonstrates superior performance compared to re- cent SOTA methods, including Semi-UIR [20], HCLR-Net [12], DiffUIR [60], and AdaIR [61], across six metrics on two datasets. _(evidence e_f9629db07d3b; source UniUIR: Considering Underwater Image Restoration as An All-in-One Learner)_

10. Additionally, the caption prompt enhances the accuracy of image reconstruction. _(evidence e_a507cd601c12; source All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model)_

11. To achieve this, we use a Spatial- Frequency Prior Generator (SFPG) to extract a compact prior Z from Xlq and Xgt, injecting it into MMoE-UIR to provide correct information for restoring the lost details. _(evidence e_6cf41fbce5a5; source UniUIR: Considering Underwater Image Restoration as An All-in-One Learner)_

12. Additionally, we integrate the input features with enhanced features to effectively capture noise characteristics from the input and gain insights into degradations. _(evidence e_db1d339c0b5f; source All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model)_

## Coverage Gaps

- Table fragments, figure captions and truncated sentences stay in the ledger; they are not report claims.
- 1/3 critical fact(s) are not covered by a selected report claim: Depth priors improve restoration quality: PSNR/SSIM rise and LPIPS falls by 0.19 dB, 0.002, 0.004.
- This report is not a citation-support judgment; `report_citation_support` remains NOT_MEASURED until calibrated.
