# Tài liệu tham khảo cho đề tài N3 — DengueAlert

Đây là toàn bộ **37 tài liệu** được trích dẫn trong `06_Report/chapters/06_tham_khao.tex`. 33 mục gốc được kiểm tra ngày 2026-11-30 (DOI qua Crossref API, arXiv qua arXiv export API, LightGBM qua OpenAlex); 4 mục đối chiếu hệ thống thực tế được bổ sung và kiểm tra DOI qua Crossref ngày 2026-12-16:

Có **13 bài** tải được PDF hợp pháp (open access hoặc arXiv). Các bài còn lại ghi DOI để tra qua thư viện trường.

**Ưu tiên đọc** (★): đọc trước khi bắt đầu code.

| Khóa trích dẫn | Tài liệu | DOI / arXiv | PDF | Vì sao quan trọng |
|---|---|---|---|---|
| `clarke2024opendengue` ★ | Clarke et al. (2024). A global dataset of publicly available dengue case count data. *Scientific Data* 11:296 | 10.1038/s41597-024-03120-7 | `2024_Clarke_OpenDengue_GlobalDengueCaseData.pdf` | Mô tả bộ nhãn D1: cột, độ phân giải, sai lệch cần xử lý |
| `bortman1999canal` ★ | Bortman (1999). Elaboración de corredores o canales endémicos mediante planillas de cálculo. *Rev Panam Salud Pública* 5(1) | 10.1590/S1020-49891999000100001 | — (SciELO, tiếng Tây Ban Nha) | Định nghĩa endemic channel, gốc của công thức ngưỡng (đặc tả §4.2) |
| `hussain2018ewars` ★ | Hussain-Alkhateeb et al. (2018). EWARS for dengue outbreaks. *PLOS ONE* 13(5) | 10.1371/journal.pone.0196811 | `2018_HussainAlkhateeb_EWARS_DengueOutbreaks.pdf` | Hệ thống cảnh báo vận hành thực tế, cách đánh giá cảnh báo |
| `colongonzalez2021vietnam` ★ | Colón-González et al. (2021). Probabilistic seasonal dengue forecasting in Vietnam (superensembles). *PLOS Med* 18(3) | 10.1371/journal.pmed.1003542 | `2021_ColonGonzalez_DengueForecastingVietnam_Superensembles.pdf` | Công trình gần nhất cho Việt Nam cấp tỉnh (D-MOSS) |
| `nguyen2022deepvn` ★ | Nguyen et al. (2022). Deep learning models for forecasting dengue fever based on climate data in Vietnam. *PLOS NTD* 16(6) | 10.1371/journal.pntd.0010509 | `2022_Nguyen_DeepLearningDengueClimateVietnam.pdf` | Baseline học sâu trên khí hậu Việt Nam |
| `shukla2026treanet` ★ | Shukla, Panja, Chakraborty et al. (2026). TREA-Net: transferable residual epidemiological adaptation network | arXiv:2607.26854 | `2026_Shukla_TREA-Net_TransferableDengueForecasting.pdf` | SOTA gần nhất với ý tưởng chuyển giao (hướng mở rộng) |
| `khondaker2026bangladesh` ★ | Khondaker & Kamrujjaman (2026). Climate-driven dengue forecasting in Bangladesh: feature-set design and lag structure | arXiv:2604.18642 | `2026_Khondaker_ClimateDengueBangladesh_LagStructure.pdf` | Thiết kế đặc trưng khí hậu có trễ |
| `johansson2019challenge` | Johansson et al. (2019). An open challenge to advance probabilistic forecasting for dengue epidemics. *PNAS* 116(48) | 10.1073/pnas.1909865116 | — (tải tự động thất bại) | Khung đánh giá dự báo dịch gắn với quyết định |
| `lowe2011brazil` | Lowe et al. (2011). Spatio-temporal modelling of climate-sensitive disease risk: EWS for dengue in Brazil. *Comput Geosci* 37(3) | 10.1016/j.cageo.2010.01.008 | — | Cảnh báo sớm SXH ở Brazil (miền nguồn) |
| `lowe2014worldcup` | Lowe et al. (2014). Dengue outlook for the World Cup in Brazil. *Lancet Infect Dis* 14(7) | 10.1016/S1473-3099(14)70781-9 | — | Cảnh báo dùng dự báo khí hậu theo mùa |
| `lowe2018barbados` | Lowe et al. (2018). Nonlinear and delayed impacts of climate on dengue risk in Barbados. *PLOS Med* 15(7) | 10.1371/journal.pmed.1002613 | `2018_Lowe_NonlinearDelayedClimateDengueBarbados.pdf` | Bằng chứng về độ trễ và tính phi tuyến của khí hậu |
| `gasparrini2010dlnm` | Gasparrini, Armstrong, Kenward (2010). Distributed lag non-linear models. *Stat Med* 29(21) | 10.1002/sim.3940 | — | DLNM, mô hình chuẩn cho ảnh hưởng trễ |
| `mordecai2017temperature` | Mordecai et al. (2017). Temperature and transmission of Zika, dengue, chikungunya. *PLOS NTD* 11(4) | 10.1371/journal.pntd.0005568 | `2017_Mordecai_TemperatureTransmissionZikaDengue.pdf` | Cơ chế nhiệt độ–lây truyền (cực đại quanh 29 °C) |
| `bhatt2013global` | Bhatt et al. (2013). The global distribution and burden of dengue. *Nature* 496 | 10.1038/nature12060 | — | Gánh nặng toàn cầu (390 triệu ca nhiễm/năm) |
| `stanaway2016burden` | Stanaway et al. (2016). The global burden of dengue (GBD 2013). *Lancet Infect Dis* 16(6) | 10.1016/S1473-3099(16)00026-8 | — | Gánh nặng bệnh tật theo vùng |
| `kraemer2015aedes` | Kraemer et al. (2015). Global distribution of *Aedes aegypti* and *Ae. albopictus*. *eLife* 4:e08347 | 10.7554/eLife.08347 | — (open access, tải tự động thất bại) | Phân bố muỗi truyền bệnh |
| `brady2020expansion` | Brady & Hay (2020). The global expansion of dengue. *Annu Rev Entomol* 65 | 10.1146/annurev-ento-011019-024918 | — | Bối cảnh mở rộng dịch |
| `menne2012ghcn` ★ | Menne et al. (2012). An overview of the GHCN-Daily database. *J Atmos Ocean Tech* 29(7) | 10.1175/JTECH-D-11-00103.1 | — | Mô tả nguồn khí hậu D2: biến, đơn vị, cờ chất lượng |
| `sparks2018nasapower` | Sparks (2018). nasapower: NASA POWER data client. *JOSS* 3(30) | 10.21105/joss.01035 | `2018_Sparks_nasapower_NASAPOWERClient.pdf` | Trích dẫn cho nguồn D4 (NASA POWER) |
| `ghemawat2003gfs` | Ghemawat, Gobioff, Leung (2003). The Google file system. SOSP | 10.1145/945445.945450 | — | Nền tảng lưu trữ phân tán (môn học) |
| `shvachko2010hdfs` | Shvachko et al. (2010). The Hadoop distributed file system. MSST | 10.1109/MSST.2010.5496972 | — | HDFS (môn học) |
| `dean2008mapreduce` | Dean & Ghemawat (2008). MapReduce. *CACM* 51(1) | 10.1145/1327452.1327492 | — | MapReduce (môn học) |
| `zaharia2016spark` ★ | Zaharia et al. (2016). Apache Spark: a unified engine for big data processing. *CACM* 59(11) | 10.1145/2934664 | — | Engine chính của pipeline |
| `melnik2010dremel` | Melnik et al. (2010). Dremel. *PVLDB* 3(1–2) | 10.14778/1920841.1920886 | — | Lưu trữ cột lồng nhau, nền của Parquet (S1–S2) |
| `wang2015kafka` | Wang et al. (2015). Building a replicated logging system with Apache Kafka. *PVLDB* 8(12) | 10.14778/2824032.2824063 | — | Kiến trúc Kafka (S5) |
| `armbrust2018structured` ★ | Armbrust et al. (2018). Structured Streaming. SIGMOD | 10.1145/3183713.3190664 | — | Engine streaming (S5) |
| `chen2016xgboost` | Chen & Guestrin (2016). XGBoost. KDD | 10.1145/2939672.2939785 | — | GBDT |
| `ke2017lightgbm` ★ | Ke et al. (2017). LightGBM. NeurIPS 30 | — (OpenAlex) | `2017_Ke_LightGBM.pdf` | Mô hình chính M1/T1, `init_model` cho tinh chỉnh |
| `grinsztajn2022tree` | Grinsztajn, Oyallon, Varoquaux (2022). Why do tree-based models still outperform deep learning on tabular data? | arXiv:2207.08815 | `2022_Grinsztajn_TreeModelsTabularData.pdf` | Lý do chọn mô hình cây thay vì học sâu |
| `lundberg2017shap` | Lundberg & Lee (2017). A unified approach to interpreting model predictions. NeurIPS 30 | arXiv:1705.07874 | `2017_Lundberg_SHAP_UnifiedInterpretation.pdf` | SHAP (E4) |
| `saito2015prc` ★ | Saito & Rehmsmeier (2015). The precision-recall plot is more informative than the ROC plot on imbalanced datasets. *PLOS ONE* 10(3) | 10.1371/journal.pone.0118432 | `2015_Saito_PrecisionRecallVsROC_Imbalanced.pdf` | Lý do PR-AUC là chỉ số chính |
| `pan2010survey` | Pan & Yang (2010). A survey on transfer learning. *IEEE TKDE* 22(10) | 10.1109/TKDE.2009.191 | — | Lý thuyết học chuyển giao |
| `zhuang2021survey` | Zhuang et al. (2021). A comprehensive survey on transfer learning. *Proc IEEE* 109(1) | 10.1109/JPROC.2020.3004555 | — | Lý thuyết học chuyển giao, negative transfer |
| `cardenas2022ewars` | Cárdenas et al. (2022). EWARS-TDR for dengue outbreaks: chikungunya and Zika. *BMC Infect Dis* 22:235 | 10.1186/s12879-022-07197-6 | — | Bổ sung 16/12: đối chiếu chỉ số vận hành EWARS-TDR |
| `lowe2016brazil` | Lowe et al. (2016). Evaluating probabilistic dengue risk forecasts for Brazil. *eLife* 5:e11285 | 10.7554/eLife.11285 | — | Bổ sung 16/12: đối chiếu hệ thống cảnh báo tại Brazil |
| `campbell2026dmoss` | Campbell et al. (2026). Performance evaluation of operational D-MOSS in Vietnam. *PLOS Glob Public Health* | 10.1371/journal.pgph.0005867 | — | Bổ sung 16/12: đối chiếu đánh giá vận hành D-MOSS tại VN |
| `areed2026edengue` | Areed et al. (2026). Updated ensemble forecasting model for Mekong Delta (E-DENGUE). *Wellcome Open Res* | 10.12688/wellcomeopenres.27274.1 | — | Bổ sung 16/12: đối chiếu mô hình ĐBSCL Việt Nam |

**Ghi chú**
- Bài Kafka gốc (Kreps et al., NetDB 2011) không có DOI và không xác minh được do bị giới hạn tốc độ API. Báo cáo thay bằng bài PVLDB 2015 của cùng nhóm tác giả, có DOI.
- Hai preprint arXiv năm 2026 (`shukla2026treanet`, `khondaker2026bangladesh`) chưa qua bình duyệt. Báo cáo trích dẫn chúng một cách thận trọng.
