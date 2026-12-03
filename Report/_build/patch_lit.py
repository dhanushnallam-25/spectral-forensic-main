s = open('lit.py', encoding='utf-8').read()

# (1) preprocessing paragraph after learning-based paragraph (end of foundations section)
anchor = '    a(("h1", "Spectral similarity and vector analysis: SAM and CVA"))'
add1 = '''    a(("p", "Preprocessing decides how much of any of this is usable. Two acquisitions three years apart differ in sun angle, atmosphere and viewing geometry, and a small registration error turns every sharp field edge into a false change. Surveys of the field [@lu04; @liu19] treat registration and radiometric correction as preconditions, not as part of detection. This project follows the same split. The Hermiston arrays arrive co-registered, and the data engine only validates shapes, rejects non-finite values, scales intensities and removes bands that carry no variance. It does not correct the atmosphere, so residual illumination effects remain in the evidence and the Noise Agent has to cope with them."))
'''
s = s.replace(anchor, add1 + anchor, 1)

# (2) SAM/CVA limitation paragraph, before the fusion equation paragraph
anchor = '    a(("p", "Spectral Forensics fuses the two measures on the unit interval.'
add2 = '''    a(("p", "The two measures fail in opposite ways, which is the argument for using both. Take a pixel whose reflectance rises by 20% in every band. Its angle is zero and its CVA magnitude is large, so SAM calls it unchanged and CVA calls it strongly changed. Now take a pixel whose spectral shape bends, with the red edge rising and the shortwave infrared falling, while total brightness stays the same. The angle is clearly positive, and the magnitude may be modest. Neither measure alone is wrong. Each answers a different question, and a fused score of both is high only when the answers agree or one of them is extreme."))
'''
s = s.replace(anchor, add2 + anchor, 1)

# (4) symbolic vs statistical paragraph at end of MAS section (before taxonomy/evaluation)
anchor = '    a(("h1", "Comparative taxonomy"))'
add4 = '''    a(("p", "The contrast with statistical reasoning is worth stating exactly. A learned classifier encodes its knowledge in weights found by optimisation, so its behaviour is only as inspectable as its architecture allows. A symbolic system encodes knowledge in rules that an expert writes and a reviewer can dispute. The trade is real. Rules do not adapt to a new scene, and their constants may be wrong. What they give in return is a complete audit trail. For a monitoring task where a human must defend each flagged field, that trade can be the right one [@russell21; @nii86]."))
    a(("h1", "Evaluation practice"))
    a(("p", "Change detection is an imbalanced problem. In the Hermiston reference about 12.8% of pixels are labelled as changed. Overall accuracy therefore rewards a detector that says no change everywhere, since it would score above 87%. The studies reviewed here report precision, recall and F1 on the changed class, or kappa, and this project does the same. Precision answers how many flagged pixels are real. Recall answers how many real changes were found. F1 is their harmonic mean."))
    a(("p", "Two further practices matter. An ablation study removes one component at a time and shows what each contributes. Noise injection perturbs one acquisition in a controlled way and checks whether the method degrades gracefully. Both are standard in engineering papers and uncommon in change-detection reports, which usually compare against other methods on a fixed benchmark. The project uses both, and it keeps the reference labels out of the investigation, using them only to score. A method that tunes thresholds on the labels it is scored against reports an optimistic number, and the surveys [@lu04; @liu19] warn about comparing methods across datasets with unlike labelling protocols."))
'''
s = s.replace(anchor, add4 + anchor, 1)

# (5) traceability table at start of positioning section
anchor = '    a(("p", "Spectral Forensics is a research prototype that adds an investigation layer'
add5 = '''    a(("p", "Table {tab:trace} lists the design decisions that come straight from the literature and the constants that implement them. Anything not in the table is an engineering choice of this project."))
    a(("table", "trace", "Design decisions traced to the literature and their constants",
       ["Decision", "Source", "Constant in the code"],
       [["Spectral angle as direction of change", "[@kruse93]", "S = 0.5 norm01(θ) + 0.5 norm01(‖b − a‖)"],
        ["Change vector magnitude", "[@johnson98; @bovolo07]", "Same fused score S"],
        ["Data-driven candidate threshold", "[@bruzzone00]", "mean + k·std, k = 1.5"],
        ["Multi-scale decomposition", "[@mallat89; @daubechies92]", "Haar wavelet, level 2"],
        ["Connected components by graph search", "[@rosenfeld66; @cormen22]", "4-connectivity, scale 8"],
        ["Shared blackboard of evidence", "[@nii86]", "EvidenceManager, three stages"],
        ["Agent framework", "[@kazil20; @terhoeven25]", "Mesa model with six agents"]],
       [2.2, 1.6, 2.1]))
'''
s = s.replace(anchor, add5 + anchor, 1)
open('lit.py', 'w', encoding='utf-8').write(s)
