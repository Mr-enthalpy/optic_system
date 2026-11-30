> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# R0b · Forward model and units

For sensor-plane displacement x, evaluate the pupil Fourier transform at x/(λf). The intensity prediction is Hλ = |FT{W(t_p + δt)}|² ⊛ S, with illuminated pupil W, equivalent periodic complex transmission t_p, nonperiodic remainder δt and finite intensity response S. Retain all interference terms. Include finite source extent, bandpass and pixel integration through physically appropriate intensity averages. No measured spectral width is available to assign to a setting.

Only demonstrable order separation on the measured domain or averaging that suppresses cross terms within measurement uncertainty permits the reduced intensity sum T(λ)[Ση_mn Bλ + ρ Rλ], with unit-integral component shapes and Ση_mn + ρ = 1. Relative order energy, an equivalent structure factor and unexplained flux each describe a different observable.

Always export the exposure-corrected integral by CFA plane, its support and its ratio to 550 nm on matched normalized support, alongside unit-integral shapes. Label this T_obs(λ; domain, plane), a relative detected signal containing illumination and detector response. Unknown power, linewidth, clipping and finite field prevent absolute throughput estimation. Ratios require a positive measurable reference integral. Model output carries a model identifier and validation tier.

Coordinates use acquired-frame pixels with CFA offsets retained and the measured center subtracted. At λ0 = 550 nm let q = λ0 u, u = x/λ in px/nm. In reference-pixel units the area-preserving image is s² Hλ(s q), s = λ/λ0. In u units its density additionally carries the constant λ0². Define all radial limits in |u|. Compare each CFA plane across settings independently.
