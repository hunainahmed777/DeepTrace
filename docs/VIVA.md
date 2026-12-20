# Viva preparation

**What does the final score mean?** Each of 16 aligned faces goes through a pretrained two-class GenD head. Take the softmax value for class 1, then average the 16 numbers. The mean can rank videos; it does not establish authenticity.

**Why use 16 samples?** It fixes the per-video work and spans the clip, as the proposal requires. It can miss brief edits between samples. Short clips repeat the closest valid frames, so some frames receive more weight.

**Where do the labels enter?** The evaluation code joins scores to the official DF26 labels after inference. Neither the model nor the face cropper receives the label.

**Why align faces?** GenD was evaluated on face crops. Five detected landmarks define a similarity transform; the aligned RGB image is resized and normalized using CLIP statistics.

**Why might 12 processes lose to two?** Decoding and alignment can overlap. GenD CPU scoring still runs centrally. Process startup, shared memory bandwidth and pressure on an 8 GB machine can outweigh the preprocessing time saved.

**Why test one multiprocessing worker?** It exposes the overhead of process startup and interprocess transfer at the same preprocessing concurrency as the sequential path.

**How do static and dynamic MPI differ?** Static rank ownership is fixed by video index. In dynamic mode, the next idle rank receives the next video. Variable clip sizes can favor dynamic assignment. Compare measured runtimes and rank activity before drawing a conclusion.

**What travels through MPI?** Rank zero sends an index and a shared-filesystem path. A worker returns aligned RGB arrays, timestamps, indices and timings. On completion it receives a termination message. With two workers, three MPI ranks participate.

**What changes with CUDA?** Several frames enter a single GPU forward pass, sometimes from multiple videos. Synchronization brackets timing. Device memory limits the batch. Batch size 32 does not mean 32 processors.

**How are speedup and efficiency calculated?** Divide sequential mean time by parallel mean time. Divide the result by preprocessing workers for efficiency. Note the separate coordinator cost.

**What does Amdahl predict?** The ideal speedup with N workers is 1 / ((1 − P) + P / N). Here P is the measured baseline fraction spent decoding and aligning. Communication and contention can put measured speedup below that estimate.

**How is correctness checked?** Compare all frame scores to the same videos in sequential order. Preserve identities through indexes and sort gathered MPI results. Report the maximum absolute difference and reject a comparison outside tolerance.

**What does AUROC measure?** It describes ranking across real and generated videos over all thresholds. Treating 3,200 correlated frames as independent examples would misstate the sample size. Use 200 video scores for the full proposal evaluation.

**What can you demonstrate?** Launch the workstation, inspect the dataset, run a local analysis, click a sample to seek, reopen its result and export it. Show the actual audit for experiment counts, host limitations and repeated measurements.
