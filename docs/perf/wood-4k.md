# What a frame costs in 0.9.2 (2026-12-24, 00:07 to 00:35 UTC)

RTX card of the Windows computer, Epic, noon, Tools/look.ps1 (names n92k4, n92hd, n92k4big, n92hdbig); feature/0.9.2 at fc2a4dde with the ground made anew.
The card was free: 1.3 GB of its memory in use before every run, no shaders left to compile. Beside it ran only the background service of BlueStacks (no player window); LDPlayer and ComfyUI were not open. Nothing was stopped.
`dlss` is DLSS Quality, `hold` the same as it is played (60 to hold), `dlaa` full resolution, `holdall` begins there (45 to hold). Milliseconds: card, game thread, render thread.

| screen | place | set | FPS | card | game | render | drawn |
|---|---|---|---|---|---|---|---|
| 4K | wood | dlss | 55.2 | 17.0 | 2.1 | 17.4 | 3840x2160 at 67 % |
| 4K | wood | notwigs | 54.6 | 19.1 | 2.1 | 19.3 | 3840x2160 at 67 % |
| 4K | wood | hold | 54.8 | 16.9 | 2.0 | 17.2 | 3840x2160 at 67 % |
| 4K | wood | dlaa | 34.1 | 27.5 | 2.1 | 28.2 | 3840x2160 at 100 % |
| 4K | wood | holdall | 54.9 | 16.9 | 2.3 | 18.0 | 3840x2160 at 67 % |
| 4K | lakehouse | dlss | 78.4 | 11.8 | 2.2 | 12.8 | 3840x2160 at 67 % |
| 4K | lakehouse | notwigs | 78.3 | 12.5 | 2.3 | 13.6 | 3840x2160 at 67 % |
| 4K | lakehouse | hold | 78.7 | 11.7 | 2.1 | 12.1 | 3840x2160 at 67 % |
| 4K | lakehouse | dlaa | 51.5 | 19.6 | 2.2 | 19.8 | 3840x2160 at 100 % |
| 4K | lakehouse | holdall | 51.6 | 18.0 | 2.3 | 19.1 | 3840x2160 at 100 % |
| Full HD | wood | native | 88.7 | 10.4 | 1.8 | 11.0 | 1920x1080 at 100 % |
| Full HD | wood | notwigs | 89.4 | 11.3 | 2.2 | 12.9 | 1920x1080 at 100 % |
| Full HD | lakehouse | native | 112.2 | 8.1 | 1.7 | 8.5 | 1920x1080 at 100 % |
| Full HD | lakehouse | notwigs | 112.1 | 8.2 | 2.3 | 8.9 | 1920x1080 at 100 % |
| 4K | wood | shadowlod | 55.9 | 17.4 | 2.2 | 17.7 | 3840x2160 at 67 % |
| 4K | wood | gi2 | 59.6 | 16.0 | 2.0 | 17.2 | 3840x2160 at 67 % |
| 4K | wood | refl2 | 55.8 | 16.5 | 2.8 | 17.3 | 3840x2160 at 67 % |
| 4K, base of 300 machines | wood | dlss | 55.1 | 17.1 | 2.3 | 17.5 | 3840x2160 at 67 % |
| Full HD, base of 300 machines | wood | native | 89.9 | 10.2 | 2.5 | 10.8 | 1920x1080 at 100 % |
| 4K | camp | dlss | 65.1 | 14.6 | 2.3 | 15.0 | 3840x2160 at 67 % |
| 4K | camp | hold | 67.4 | 13.6 | 2.3 | 14.1 | 3840x2160 at 67 % |
| 4K | camp | dlaa | 42.1 | 22.7 | 2.8 | 23.1 | 3840x2160 at 100 % |
| 4K | camp | holdall | 43.6 | 21.5 | 2.5 | 22.0 | 3840x2160 at 100 % |
| 4K, base of 300 machines | lakehouse | dlss | 77.7 | 11.9 | 2.4 | 12.4 | 3840x2160 at 67 % |
| Full HD, base of 300 machines | lakehouse | native | 111.0 | 8.2 | 2.5 | 8.2 | 1920x1080 at 100 % |

## Does DLSS settle?

Yes: it never swung. With `hold` it took 67 % once and stayed there in all three places (55, 79 and 67 FPS). With `holdall` it stayed at 100 % by the lake house (52) and in the camp (44), and in the wood went down once, after six seconds at 34 FPS, to 67 % and stayed at 55.

## The thick wood at 4K DLSS Quality, by pass (ProfileGPU, frame 18 ms)

| pass | with twigs | -gxnotwigs |
|---|---|---|
| Nanite::VisBuffer | 5.4 | 5.4 |
| RenderDeferredLighting (Lumen, reflections, sun) | 2.8 | 3.2 |
| PostProcessing (DLSS in it) | 1.9 | 1.9 |
| ShadowDepths | 1.7 | 1.3 |
| BasePass | 1.4 | 1.4 |
| VolumetricCloud | 1.0 | 0.7 |
| RenderDeferredLighting, second | 0.4 | 0.4 |
| ComputeVolumetricFog | 0.2 | 0.2 |
| StochasticLighting | 0.2 | 0.2 |
| NaniteBasePass | 0.2 | 0.2 |

The twigs cost nothing that can be measured. One step down: gi2 gives 59.6 FPS instead of 55.2, refl2 55.8 and shadowlod 55.9. The base of 300 machines stands beside the camp, half a kilometre and more from these two places, and changes nothing there; it says nothing about the FPS inside such a base.
