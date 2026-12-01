# tiny-voca PT-PT 2.1.1

1 December 2026. Version 2.1 with three pronunciation fixes, and a mini version at half the size.

## Pronunciation: pronuncia-pt 0.4.6

- «de molho» (soaking) is always closed, «môlho», also when another «de» follows: «pôr o bacalhau de molho de véspera» used to fall into the «molho de X» rule (a bundle, «mólho»). A bundle of herbs stays open («um molho de coentros»).
- «padeiro» and «padaria» keep the open «a» of their crasis, «pàdeiro» and «pàdaria»; the rules reduced it.
- 17 of the 38,490 training sentences read differently, all with «padeiro» or «padaria».
- The JavaScript port (`docs/pronuncia.js`) gives the same phonemes as Python in 13,683 of 13,683 test texts; 30 of 30 pronuncia-pt tests pass, with new cases for «molho» and «padeiro».

## The mini version

`tiny-voca-pt-pt-2.1.1-mini.pt` stores every weight as a 16-bit float instead of 32: 14.9 MB instead of 29.6. The weights are read back into 32-bit floats, so it runs on the same code. It is an alternative for tight space, not a successor. Measured on 5 sentences (3 F07, 2 M02, same seed) against the full version:

- pitch: median difference 0 semitones, 95th percentile 0.1 to 0.3;
- voicing: the same in 97 to 99.5 % of the frames;
- mel spectrum: 0.2 to 0.7 dB apart on average;
- by ear: in blind pairs, two listeners picked the mini 7 times in 9, which chance gives about 9 % of the time; a small difference can sometimes be heard.

## Files

- `tiny-voca-pt-pt-2.1.1.pt`, 29.6 MB, sha256 `5a4f4ddd3ebc2b38e32aca723b0f79db487f46d1be5c6e197ff2fcf3f7eae008`
- `tiny-voca-pt-pt-2.1.1-mini.pt`, 14.9 MB, sha256 `3f0e701684bdc17c8c2852f07da0e287cc5d2b2c182a6071b80d08f05b9b11f8`
- The browser demo keeps the 2.1 ONNX file and moves to pronuncia.js 0.4.6.
- 2.1, 2.0 and 1.1 stay available; each checkpoint checks the pronunciation it was made for (2.1 with pronuncia-pt 0.4.5, the `v2.1` tag).
