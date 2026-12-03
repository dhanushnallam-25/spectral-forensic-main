"""Report-only chapters (everything except the literature review)."""
from lit import FIG

ABSTRACT = (
    "Two hyperspectral images of the same place rarely differ for one reason. Crops are harvested or sown, but sensors also add noise, "
    "illumination shifts, and bands that carry no signal. A single threshold on a difference image cannot tell these apart, and it cannot say why a pixel changed. "
    "Spectral Forensics is a deterministic multi-agent system that investigates the evidence behind each difference. It uses no machine learning: "
    "every output follows from signal-processing formulas, graph traversal and explicit rules. Six Mesa agents share an evidence blackboard. "
    "The Spectral Agent fuses the spectral angle and change vector magnitude, the Wavelet Agent measures change energy by scale, the Temporal Agent scores the size of the difference, "
    "the Spatial Agent finds connected components by breadth-first and depth-first search, the Noise Agent estimates how much a candidate resembles a disturbance, "
    "and the Decision Agent combines everything into one of four verdicts. A factor module clubs the 198 usable Hyperion bands into five physical groups and ranks agricultural causes for any chosen pixel. "
    "On the EO-1 Hyperion Hermiston scene (390 × 200 × 242) the system flags 9,328 genuine-change pixels, 12.0% of the valid scene, with precision 0.963, recall 0.900 and F1 0.930 against the 9,986 reference change pixels. "
    "Under 1% impulse noise it keeps F1 at 0.754 where a threshold baseline falls to 0.029. The work also reports its limits, including a spectral-only ablation that scores slightly higher than the full system."
)
KEYWORDS = "hyperspectral change detection, multi-agent systems, Mesa, spectral angle mapper, wavelet analysis, symbolic AI, explainability"


def intro_blocks():
    B = []; a = B.append
    a(("h1", "Background and problem statement"))
    a(("p", "A hyperspectral sensor records reflected light in hundreds of narrow bands. Materials that look alike in a colour photograph, such as green wheat and green weeds, separate cleanly in such a spectrum. Compare two acquisitions of one field and you can, in principle, see what changed on the ground."))
    a(("p", "In practice the difference image mixes several things. Some pixels show real land-cover change. Others reflect sensor noise, a shift in sun angle, or a band that was never calibrated. A threshold on the difference marks all of them alike. Learning-based detectors improve the marking but add a second problem: they return a label without a trace of why [@wang19; @liu19]."))
    a(("p", "Given two co-registered Hyperion cubes T1 and T2 of the same area, the task is to decide for each pixel whether the difference is a genuine change, a suspected disturbance, an unresolved case, or no change. For pixels judged genuine, the system should also say which agricultural process best matches the spectral shift. All of this must come from readable rules."))
    a(("h1", "Research questions"))
    a(("ol", ["Can five independent evidence measures, kept separate until a final fusion step, separate genuine change from noise better than one thresholded difference?",
              "Does a noise hypothesis, tested next to the detector, protect the result when impulse noise is added?",
              "Can the 242 Hyperion bands be reduced to a few physical factors that support a rule-based explanation of agricultural change?",
              "How large is the gap between what the rules claim and what the reference labels confirm?"]))
    a(("h1", "Objectives"))
    a(("ol", ["Implement the spectral, wavelet, temporal, spatial and noise measures as separate Mesa agents that communicate only through a shared blackboard.",
              "Define a documented decision rule with four verdicts and an explicit agreement score.",
              "Track the surviving band indices through preprocessing in kept_band_idx and club the 198 kept bands into five physical factors.",
              "Provide explain_pixel(row, col, domain), which returns REAL CHANGE: YES or NO and a ranked list of probable causes.",
              "Evaluate on the Hermiston scene with an ablation study, a threshold baseline and four noise scenarios, and report negative findings as plainly as positive ones.",
              "Expose the whole investigation through a Streamlit dashboard with a Pixel Forensic Investigation panel."]))
    a(("h1", "Contributions"))
    a(("p", "The project contributes a working six-agent blackboard system for hyperspectral change attribution, a band-clubbing module with a rule-based cause ranking, and an evaluation that includes ablations and noise injection on real data. Everything is open in the project repository [@repo]. The system is zero-ML by construction. The code contains no neural network, no learned weight and no scikit-learn classifier. Fixed constants such as the 0.30, 0.20, 0.20, 0.20 and 0.10 decision weights are proposed starting values written in config.json, and nothing fits them to the reference labels."))
    a(("h1", "Scope of the report"))
    a(("p", "Chapter 2 is the literature review. Chapter 3 sets out requirements and the dataset. Chapters 4 and 5 give the architecture and the implementation. Chapter 6 covers testing, Chapter 7 reports results, and Chapter 8 concludes with limitations and future work."))
    return B


def reqs_blocks():
    B = []; a = B.append
    a(("h1", "Requirements from the research gaps"))
    a(("p", "The gap map in Chapter 2 (Table {tab:gaps}) translates directly into requirements. The system must keep evidence types separate (G2), model noise as a hypothesis (G3), compute spatial context with an auditable graph method (G4), run without training labels (G5), group bands physically (G6), and let a user interrogate any pixel (G7). Cause attribution (G1) sits on top of all of them."))
    a(("h1", "Software requirements"))
    a(("table", "software", "Principal software requirements",
       ["Component", "Version used", "Role"],
       [["Python", "3.12", "Runtime for every module"],
        ["Mesa", "3.5.4 installed; requirements.txt allows 3.0 up to 3.3", "Agent model, scheduling of the three stages"],
        ["NumPy and SciPy", "2.5.5 and 1.18.1", "Array maths, filters, labelled arrays"],
        ["PyWavelets", "1.8.0", "Haar 2-D DWT for the Wavelet Agent"],
        ["Streamlit", "1.67.0", "Dashboard and Pixel Forensic panel"],
        ["pandas and Matplotlib", "2.1 or later, 3.8 or later", "Tables, metrics and plots"],
        ["pytest", "any recent release", "43 unit and integration tests"]],
       [1.4, 2.3, 2.2]))
    a(("h1", "Hardware requirements"))
    a(("p", "No special hardware is needed. The development machine is a Windows 11 laptop. A full investigation of the Hermiston scene took 13.7 seconds on it. The complete experiment suite, which repeats the investigation for five scenarios and four ablation levels, took a few minutes. Memory use is dominated by the two float32 cubes, about 75 MB each."))
    a(("h1", "Dataset: EO-1 Hyperion Hermiston"))
    a(("p", "The primary data are the Hermiston scene from the Hyperion change-detection collection [@heras16], an irrigated agricultural area imaged in 2004 and 2007. Hyperion has 242 bands [@pearlman03]. The processed folder dataset/processed holds T1.npy, T2.npy, ground_truth.npy, valid_mask.npy and hermiston_metadata.json. The loader in data_engine/dataset_loader.py also accepts the legacy names hermiston_t1.npy and T1_2004.npy, and falls back to dataset/hermiston when dataset/processed is absent."))
    a(("table", "dataset", "The Hermiston scene as loaded",
       ["Property", "Value"],
       [["Spatial size and bands", "390 × 200 pixels × 242 bands"],
        ["Valid pixels", "78,000 (none masked, none non-finite)"],
        ["Reference change pixels", "9,986, spread over five classes"],
        ["Class 1 / 2 / 3", "5,558 / 1,331 / 79 pixels"],
        ["Class 4 / 5", "1,557 / 1,461 pixels"],
        ["Unchanged reference pixels", "68,014"],
        ["Intensity scale (divisor)", "4,971.78"]],
       [2.4, 3.5]))
    a(("p", "The five reference classes carry no legend in the files supplied. They are used as change versus no change for scoring. They are not mapped to named processes, and the report never claims that class 1 is a particular crop."))
    return B


def design_blocks():
    B = []; a = B.append
    a(("h1", "System architecture"))
    a(("p", "The architecture has three layers. A data engine prepares the cubes and computes the stateless measures. A Mesa InvestigationModel runs the agents and owns the blackboard. A presentation layer, the Streamlit dashboard and the command-line runner, reads the verdicts and the explanation. Figure {fig:arch} shows the flow. Reference labels enter only at the evaluation step, never the investigation."))
    a(("fig", "arch", FIG + "f_arch.png", "System architecture of Spectral Forensics.", 5.6))
    a(("h1", "Data engine and band tracking"))
    a(("p", "preprocessing.py validates that T1 and T2 share a shape, rejects non-finite values, scales intensities and builds a validity mask. It also drops bands that carry no variance. On Hermiston those are the 44 bands 0 to 6, 57 to 75 and 224 to 241 (0-based), which are uncalibrated or lie in water-absorption windows. The 198 survivors are listed in the new field PreprocessingReport.kept_band_idx, so any later column can be traced to its original Hyperion band."))
    a(("p", "factor_analysis.py clubs the kept bands into five physical factors (Figure {fig:bands}, Table {tab:factors}). For each factor, the mean reflectance over its member bands is taken on each date. The bitemporal shift is the normalised difference (m2 − m1) / (|m1| + |m2|), which is bounded in [−1, 1] and does not depend on any scene-wide statistic."))
    a(("fig", "bands", FIG + "f_bands.png", "The 242 Hyperion bands: 44 dropped (hatched) and 198 clubbed into five factors.", 6.0))
    a(("table", "factors", "Physical factors and their member bands",
       ["Factor", "Band indices", "Count", "Approx. region", "Physical meaning"],
       [["factor_vis", "7 to 34", "28", "426–700 nm", "Chlorophyll, surface albedo"],
        ["factor_red_edge", "35 to 56", "22", "701–915 nm", "Early canopy vigour"],
        ["factor_nir", "76 to 94", "19", "915–1100 nm", "Biomass plateau"],
        ["factor_swir1", "95 to 179", "85", "1100–1950 nm", "Canopy and soil water"],
        ["factor_swir2", "180 to 223", "44", "1950–2400 nm", "Soil minerals, dry residue"]],
       [1.3, 1.0, 0.6, 1.2, 1.8]))
    a(("h1", "The six agents"))
    a(("p", "Agents inherit from one base class, InvestigatorAgent, and expose a single investigate() method. The InvestigationModel runs them in three stages. Spectral, Wavelet, Temporal and Spatial run first. The Noise Agent runs second because it reads their maps. The Decision Agent runs last. Every result is posted to the EvidenceManager, which stores maps in _maps, extras in _extras and a log of who wrote what. Table {tab:agents} lists the roles."))
    a(("table", "agents", "Agent responsibilities and outputs",
       ["Agent", "Stage", "Computation", "Output on blackboard"],
       [["Spectral (S)", "1", "0.5 SAM + 0.5 CVA, candidate mask, five factor shifts", "spectral, sam, cva, candidate, factor_*"],
        ["Wavelet (W)", "1", "Haar DWT level 2 of the CVA map", "wavelet, hf_ratio"],
        ["Temporal (T)", "1", "Logistic function of the z-scored change size", "temporal"],
        ["Spatial (P)", "1", "BFS or DFS connected components", "spatial"],
        ["Noise (N)", "2", "Mean of four disturbance clues", "noise"],
        ["Decision", "3", "Weighted fusion, agreement, verdict rules", "final_score, agreement, classification"]],
       [1.1, 0.5, 2.5, 1.8]))
    return B


def impl_blocks():
    B = []; a = B.append
    a(("h1", "Evidence agents"))
    a(("p", "The Spectral Agent computes SAM and CVA per pixel through spectral_analysis.py, fuses them with equal weights as shown in Chapter 2, and posts the candidate mask where S exceeds mean + k·std. With k = 1.5 it marks 9,328 candidates on Hermiston. It also posts the five factor shifts, so the three later stages and the explanation panel can reuse them. Its report lists factor_band_counts of 28, 22, 19, 85 and 44 bands."))
    a(("p", "The Wavelet Agent calls pywt.wavedec2 with the Haar wavelet at level 2 on the CVA map. It posts the normalised approximation magnitude as evidence and hf_ratio, the share of energy in the detail bands. On Hermiston the mean high-frequency share is 0.0466, so most change energy sits at coarse scale."))
    a(("p", "The Temporal Agent standardises the CVA magnitude to a z-score and applies a logistic function, T = 1 / (1 + exp(−(z − k))) with k = 1.0. Pixels about one standard deviation above the scene mean score 0.5. It cannot measure duration or recurrence, because only two dates exist. The agent's report says so."))
    a(("p", "The Spatial Agent labels 4-connected components of the candidate mask with BFS, and the cross-check option uses DFS. It scores each pixel with P = 1 − exp(−(s − 1)/8). On Hermiston it finds 48 components, the largest with 4,050 pixels, and 10 isolated candidates that score zero."))
    a(("p", "The Noise Agent averages four clues: 1 − P, the high-frequency share, the local inconsistency of the CVA map against its 3 × 3 mean, and 1 − S. Its mean on Hermiston is 0.463. Table {tab:evmeans} gives the mean of every evidence map."))
    a(("table", "evmeans", "Mean evidence on the Hermiston scene and separation between reference classes",
       ["Evidence", "Mean over valid pixels", "Changed minus unchanged (reference)"],
       [["S spectral", "0.187", "+0.716"],
        ["W wavelet", "0.181", "+0.642"],
        ["T temporal", "0.284", "+0.556"],
        ["P spatial", "0.133", "+0.920"],
        ["N noise", "0.463", "−0.370"],
        ["G decision", "0.229", "not applicable"],
        ["Agreement", "0.670", "not applicable"]],
       [1.6, 2.0, 2.3]))
    a(("p", "The right-hand column compares mean evidence on reference-changed pixels with mean evidence on reference-unchanged pixels. Spatial evidence separates the groups most, which fits the compact circular fields of the scene. Noise suspicion is lower on changed pixels, as it should be."))
    a(("h1", "Decision fusion and verdict rules"))
    a(("p", "The Decision Agent combines the terms with fixed weights:"))
    a(("eq", "G = 0.30 S + 0.20 W + 0.20 T + 0.20 P + 0.10 (1 − N)"))
    a(("p", "Weights are renormalised over the agents that are switched on, which is what makes the ablation possible. Disagreement is the standard deviation of the active terms, and agreement is 1 − clip(std / 0.5, 0, 1). Only candidate pixels receive a verdict other than No change. The rules apply in the order of Table {tab:verdicts}."))
    a(("table", "verdicts", "Verdict rules and thresholds (config.json, decision block)",
       ["Code", "Verdict", "Condition on a candidate pixel", "Threshold"],
       [["2", "Noise-suspected", "N ≥ noise_high and P < strong_spatial", "0.60 and 0.50"],
        ["1", "Genuine Change", "G ≥ genuine_min and spread ≤ conflict_max", "0.45 and 0.30"],
        ["3", "Uncertain", "Spread above conflict_max, or G ≥ uncertain_min", "0.30 and 0.30"],
        ["0", "No Change", "None of the above, and every non-candidate pixel", "none"]],
       [0.5, 1.4, 2.9, 1.1]))
    a(("p", "The report text calls the disagreement limit disagreement_max. The configuration key is conflict_max. G is a support score and not a probability. Nothing calibrates it."))
    a(("h1", "Cause attribution and explain_pixel"))
    a(("p", "cause_rule_scores() in factor_analysis.py scores five agricultural outcomes from the five factor shifts. SWIR-1 is read with its sign flipped, because liquid water absorbs there: moisture rising means SWIR-1 reflectance falling. Rules are sums of positive parts. For example, Active Crop Growth / Greening adds the NIR rise, the red-edge rise, the visible fall and the moisture rise. Crop Harvesting / Transition to Bare Soil adds the NIR fall, the red-edge fall, the SWIR-2 rise and the visible rise. Crop Rotation / Species Change scales |red edge − NIR| and |SWIR-1| by the spectral score S. Irrigation / Soil Moisture Change uses the SWIR-1 shift less half the NIR shift, and Crop Stress / Senescence / Drying adds the moisture fall, the NIR fall and the SWIR-2 rise."))
    a(("p", "The raw scores are multiplied by a domain profile and normalised to percentages. Agricultural Land uses equal multipliers. Vegetation & Irrigation Stress raises Irrigation and Stress to 1.4 and lowers Harvesting and Rotation to 0.8. General Land Cover is the third profile. The percentages are rule-alignment shares. They are not probabilities."))
    a(("p", "DecisionAgent.explain_pixel(row, col, domain) replays one decision. It returns the verdict, G, the agreement, the per-agent contribution table, the five factor shifts, the ranked causes and a sentence of explanation. The REAL CHANGE flag is YES only for verdict 1. The causes are returned for every verdict, because they describe the spectral shift and not the verdict."))
    a(("h1", "User interface"))
    a(("p", "app.py is a Streamlit application with six tabs: The scene, Agent board, Verdict, Spatial comparison, Experiment lab and Keywords. The sidebar offers the scene source (demo or Hermiston), the random seed, the genuine threshold, the noise threshold, candidate sensitivity k, a switch that counts uncertain pixels as change, the Domain profile selector, and an ablation playground that enables or disables each agent. Launch investigation runs the model. The Pixel forensic investigation panel sits under the Verdict tab. It opens on the strongest genuine pixel and accepts any row and column. Section 7.6 shows it."))
    a(("h1", "Repository layout"))
    a(("table", "layout", "Where each concern lives in the repository",
       ["Folder or file", "Content"],
       [["data_engine/", "preprocessing, dataset_loader, spectral, wavelet, temporal, spatial analysis, graph_algorithms, factor_analysis"],
        ["mesa_system/", "InvestigationModel, EvidenceManager and the six agents"],
        ["research_module/", "baseline, ablation, evaluation, noise injection, experiment runner"],
        ["app.py, main.py", "Streamlit dashboard, command-line pipeline"],
        ["config.json, config.py", "Every threshold, weight and search path"],
        ["tests/", "test_pipeline, test_factor_analysis, test_dataset_loader"]],
       [1.7, 4.2]))
    return B


def test_blocks():
    B = []; a = B.append
    a(("p", "The test suite has 43 tests in three files, all passing at the last run. It uses small synthetic arrays, so it runs without the Hermiston data. Table {tab:tests} gives the scope."))
    a(("table", "tests", "Test files and what they cover",
       ["File", "Tests", "What is checked"],
       [["test_pipeline.py", "17", "Evidence functions, input validation, agent maps, decision rules, ablation switches, BFS and DFS agreement, end-to-end run without labels"],
        ["test_factor_analysis.py", "16", "Band grouping, kept_band_idx mapping, factor bounds in [−1, 1], cause scores, domain profiles, explain_pixel output and error cases"],
        ["test_dataset_loader.py", "10", "Three file-naming schemes, search order across dataset/processed and dataset/hermiston, valid_mask handling, shape mismatch rejection, metadata names"]],
       [1.7, 0.6, 3.6]))
    a(("p", "Two checks guard against silent errors. Every evidence map must match the input height and width, because a misaligned map would corrupt fusion without raising an exception. And the investigation must run with no reference map at all, which the integration tests exercise. A separate headless check with Streamlit's AppTest selects the Hermiston option, launches an investigation and confirms the page renders with zero warnings."))
    a(("p", "Testing found two real defects during development. A factor-score helper referenced an undefined variable, which testing exposed. And the loader accepted only hermiston_t1.npy, so a folder holding T1.npy was reported as missing. Both are fixed and covered by tests."))
    return B


def results_blocks():
    B = []; a = B.append
    a(("h1", "Experimental setup"))
    a(("p", "All numbers come from the final code on the Hermiston scene with random seed 42 and the shipped config.json. Reference labels are collapsed to changed (9,986 pixels) and unchanged (68,014 pixels) for scoring. The baseline is a plain SAM plus CVA difference with a mean + 2.0·std threshold, the form most surveys describe. The multi-agent system uses candidate k = 1.5. The two settings differ, so the comparison in Table {tab:main} is not a controlled one."))
    a(("h1", "Main result"))
    a(("p", "Every one of the 9,328 candidates was judged Genuine Change. That is 12.0% of the 78,000 valid pixels. Noise-suspected and Uncertain counts are both zero on the unperturbed scene. Table {tab:main} gives the confusion counts and metrics. Figure {fig:scene} shows the verdict map beside the reference classes."))
    a(("table", "main", "Hermiston: threshold baseline versus the full multi-agent system",
       ["Method", "TP", "FP", "FN", "Precision", "Recall", "F1", "FPR"],
       [["Baseline, k = 2.0", "8,726", "156", "1,260", "0.982", "0.874", "0.925", "0.0023"],
        ["Multi-agent, k = 1.5", "8,983", "345", "1,003", "0.963", "0.900", "0.930", "0.0051"]],
       [1.5, 0.6, 0.5, 0.6, 0.75, 0.65, 0.55, 0.65]))
    a(("fig", "scene", FIG + "f_scene.png", "Hermiston T1 and T2 in bands 29, 19 and 12, the five reference classes, and the agent verdict map.", 6.2))
    a(("p", "The baseline is more precise. The agents find more of the change. F1 differs by 0.005, which is too small to claim a win. The honest reading is that, on clean data, the agent system matches a good threshold, and the benefit of the extra machinery must come from somewhere else. Table {tab:perclass} shows where the misses fall."))
    a(("table", "perclass", "Share of each reference class flagged as Genuine Change",
       ["Reference class", "Pixels", "Flagged genuine", "Rate"],
       [["1", "5,558", "4,883", "0.879"], ["2", "1,331", "1,196", "0.899"], ["3", "79", "79", "1.000"],
        ["4", "1,557", "1,529", "0.982"], ["5", "1,461", "1,296", "0.887"]],
       [1.5, 1.2, 1.5, 1.0]))
    a(("p", "In total 8,983 of 9,986 reference change pixels are found, and 345 pixels outside the reference are flagged. The evidence maps in Figure {fig:evidence} show why. The circular fields dominate every map, and the Noise map is the near mirror of the others."))
    a(("fig", "evidence", FIG + "f_evidence.png", "Evidence maps written to the blackboard: S, W, T, P, N and the final score G.", 6.4))
    a(("h1", "Ablation study"))
    a(("p", "The Spectral Agent was run alone, then agents were added one at a time (Figure {fig:ablation}, Table {tab:ablation}). The full system does not beat the spectral-only configuration. Spectral alone scores F1 0.9346, and the full system 0.9302. Adding the Spatial Agent lowers precision slightly on clean data, because small candidate clusters on field edges get discounted but not removed. The extra agents earn their place in the noise tests below, not here."))
    a(("table", "ablation", "Ablation on clean Hermiston",
       ["Level", "Configuration", "Precision", "Recall", "F1"],
       [["A", "Spectral only", "0.9725", "0.8996", "0.9346"], ["B", "Spectral + Wavelet", "0.9713", "0.8981", "0.9332"],
        ["C", "Spectral + Wavelet + Spatial", "0.9653", "0.8927", "0.9276"], ["D", "Full system (5 agents + Decision)", "0.9630", "0.8996", "0.9302"]],
       [0.6, 2.7, 0.9, 0.8, 0.8]))
    a(("fig", "ablation", FIG + "f_ablation.png", "Precision, recall and F1 of the baseline and the four ablation levels on clean Hermiston.", 5.4))
    a(("h1", "Noise tests"))
    a(("p", "Four perturbations were applied to T2: Gaussian noise at 5% of the data standard deviation, impulse noise on 1% of values, a 20% localised spectral modification in an unchanged area, and the last two combined. Figure {fig:noise} and Table {tab:noise2} show the outcome."))
    a(("table", "noise2", "F1 under noise scenarios, Hermiston",
       ["Scenario", "Baseline F1", "Full system F1", "Full: Noise-suspected pixels"],
       [["A original", "0.925", "0.930", "0"], ["B Gaussian", "0.924", "0.930", "0"], ["C impulse", "0.029", "0.754", "329"],
        ["D local modification", "0.852", "0.859", "0"], ["E noise + modification", "0.850", "0.859", "0"]],
       [1.9, 1.2, 1.3, 1.7]))
    a(("fig", "noise", FIG + "f_noise.png", "F1 of the baseline and the full system across the five scenarios.", 5.4))
    a(("p", "Impulse noise is where the design pays off. The baseline collapses to F1 0.029, with precision 0.147 and recall 0.016, because extreme values inflate the standard deviation and push the threshold out of reach. The full system keeps F1 at 0.754 with precision 0.970 and recall 0.617. It labels 329 pixels Noise-suspected, 328 of which lie on reference-unchanged ground. Gaussian noise at this level changes almost nothing. On the demo scene the same impulse test gives 26 Noise-suspected pixels and F1 0.889 against 0.676."))
    a(("p", "One caveat applies. Under impulse noise the candidate set shrinks to 6,695 pixels, so the effective threshold moves. Part of the gain comes from a more stable statistic, so the Noise Agent explains only the rest. The localised-modification test is a miss for both methods. The planted 40 × 40 patch counts as change in the reference, almost none of it is detected, and recall falls from 0.900 to 0.774. The full system ends 0.007 above the baseline in F1."))
    a(("h1", "Cause attribution"))
    a(("p", "Of the 9,328 genuine pixels, 6,144 rank Crop Harvesting / Transition to Bare Soil first, 3,129 rank Active Crop Growth / Greening first and 55 rank Crop Stress / Senescence / Drying first. Mean rule shares are 37.96%, 30.11%, 25.01%, 5.59% for Rotation and 1.33% for Irrigation. The mean factor shifts on genuine pixels are +0.118 for visible, −0.061 for red edge, −0.074 for NIR, +0.029 for SWIR-1 and +0.181 for SWIR-2."))
    a(("fig", "causes", FIG + "f_causes.png", "Left: top-ranked cause for 9,328 genuine pixels. Right: detection rate by reference class.", 6.2))
    a(("p", "The ranking lines up closely with the reference classes. All 4,883 flagged class-1 pixels rank Harvesting first. Classes 3, 4 and 5 rank Greening first, in 79, 1,529 and 1,296 pixels. Class 2 splits 1,194 to 2. That consistency suggests the rules respond to real spectral differences between groups. It is not validation, because the reference classes have no legend and no ground truth exists for the causes. Changing the domain profile moves the ranking as designed. Under Vegetation & Irrigation Stress the top cause is Stress for 5,922 pixels, and under General Land Cover Harvesting leads with 6,229."))
    a(("h1", "Dashboard and Pixel Forensic Investigation"))
    a(("p", "Figure {fig:sverdict} shows the case verdict. The dashboard reports 12.0%, 9,328 Genuine Change and 68,672 No Change pixels. Figure {fig:sboard} shows the Agent board with one heat map per agent."))
    a(("fig", "sverdict", FIG + "s_verdict.png", "Streamlit case verdict for Hermiston: counts, verdict map and reference map.", 4.4))
    a(("fig", "sboard", FIG + "s_board.png", "Agent board: average score and evidence map per agent.", 3.4))
    a(("p", "Figure {fig:spixel} shows the Pixel Forensic Investigation panel at row 281, column 175. The banner reads REAL CHANGE: YES with G = 0.99 and agreement 0.97. The contribution table shows S 1.000, W 1.000, T 0.962, P 1.000 and N 0.006, contributing 0.300, 0.200, 0.192, 0.200 and 0.099. The factor shifts are visible −0.182, red edge +0.535, NIR +0.554, SWIR-1 +0.294 and SWIR-2 −0.398. Under the Agricultural Land profile the ranking is Greening 61.5%, Rotation 16.2%, Stress 14.3%, Irrigation 8.0% and Harvesting 0.0%. Every figure on the panel can be recomputed by hand from the formulas in Chapter 5."))
    a(("fig", "spixel", FIG + "s_pixel.png", "Pixel Forensic Investigation panel for pixel (281, 175).", 4.6))
    a(("h1", "Discussion and limitations"))
    a(("p", "Four findings need stating plainly. First, on clean Hermiston the full system is not better than spectral evidence alone. Second, the baseline comparison uses different k values, so it shows parity and not superiority. Third, the Noise-suspected and Uncertain verdicts never fire on the unperturbed scene, so the machinery that distinguishes them is tested only under injected noise. Fourth, the cause ranking is rule alignment with no ground truth behind it."))
    a(("p", "Two smaller issues remain. The level-2 Haar map is blocky, which the Wavelet map in Figure {fig:evidence} shows. And the dashboard draws some map titles in dark text on the dark Verdict page, which makes them hard to read. Neither changes a number."))
    a(("p", "The source code and the experiment scripts are in the project repository, https://github.com/sreesaicharan/spectral-forensic [@repo]. Access is restricted to the guide and the team, as the submission guidelines require."))
    return B


def conclusion_blocks():
    B = []; a = B.append
    a(("p", "Spectral Forensics investigates the evidence behind a hyperspectral difference instead of reporting the difference alone. Six Mesa agents, a blackboard, a documented fusion rule and a band-clubbing module together turn two Hyperion cubes into verdicts and, for each pixel, a ranked list of probable agricultural causes. No part of the system learns from data."))
    a(("p", "On Hermiston the system flags 9,328 genuine-change pixels, 12.0% of the scene, with F1 0.930. That equals a good threshold on clean data and clearly beats it under impulse noise, 0.754 against 0.029. The cause ranking is internally consistent with the reference classes but unverified."))
    a(("p", "Several extensions follow. A third acquisition date would let the Temporal Agent separate persistent change from temporary change. Reference data with a class legend, or field records, would allow the cause rules to be validated and their constants tuned on held-out areas. A finer wavelet treatment would remove the blocky map. Evaluation on other benchmark scenes would test generalisation. And the dashboard could export a per-pixel investigation report."))
    return B
