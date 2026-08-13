# Exposure & Color Director v2
Use numeric/enum targets, not adjectives only: day/dawn_dusk/night/custom profile; exposure reference; white-balance Kelvin; midtone/skin priority; max crushed-black %, max deep-shadow %, max highlight-clip %; `preserve_detail` vs intentional silhouette; base/secondary/accent/neutral color families; global wash forbidden by default.

Default image-level safety rails for tests: day crushed<=2%, deep shadow<=25%; dawn/dusk crushed<=3%, deep shadow<=35%; night crushed<=5%, deep shadow<=55%. Exceptions require exact silhouette region + narrative reason.
