import type { LightMood } from './types';

const mood = (
  room: string,
  sky: string,
  ground: string,
  key: string,
  ambient: number,
  keyPower: number,
): LightMood => ({ room, sky, ground, key, ambient, keyPower });

/**
 * Named lights, ordered roughly from night to noon: the colour of the horizon, of the sky overhead, of the light bounced off
 * the ground, and of the sun or moon; then how strong the sky is, and how strong the sun.
 */
export const MOODS = {
  farmNight: mood('#2e4166', '#16233f', '#1d2620', '#a9c2ff', 1.45, 2.10),
  farmBeforeDawn: mood('#6e6a92', '#31406c', '#2a2c2a', '#c3c0f0', 1.30, 2.00),
  farmDawn: mood('#e0a59a', '#6d86b4', '#4c4638', '#ffc49a', 0.95, 2.70),
  farmSunrise: mood('#f0c08e', '#7f9fca', '#5a5238', '#ffcf96', 0.95, 3.30),
  farmMorning: mood('#e6dcc2', '#6f9fd4', '#626040', '#ffe9c8', 1.00, 3.70),

  seaSurface: mood('#cfe3ea', '#5a97cc', '#2c5a66', '#fff0da', 1.00, 3.60),
  seaShallow: mood('#6fb6c2', '#8fd4dc', '#6a7a64', '#d8fff4', 1.05, 2.90),
  seaSand: mood('#4f9db0', '#7cc8d4', '#7a7458', '#cdf6f0', 1.05, 2.70),
  seaDeep: mood('#1c4a68', '#2c6a8c', '#22383c', '#a6e0f4', 1.10, 1.90),
  seaLeap: mood('#f2bb8c', '#7c94bc', '#3c5058', '#ffc48c', 0.95, 3.30),

  jungleMorning: mood('#c9d6b4', '#7fa4c0', '#4a5a30', '#fff0cc', 0.95, 3.50),
  jungleGarden: mood('#dcdcc4', '#7aa6cc', '#56603a', '#fff0d2', 1.00, 3.60),
  jungleFruit: mood('#e8d4a8', '#88a8c4', '#5c5a34', '#ffe6b4', 0.95, 3.60),
  jungleRiver: mood('#bcd4c4', '#78a8c0', '#445638', '#fff2d6', 1.00, 3.30),
  jungleRainbow: mood('#b8c8d8', '#5f8ec4', '#4e5c3c', '#fff0d8', 1.00, 3.40),

  townMorning: mood('#d4e0e4', '#6a9cd0', '#6c685c', '#fff0d8', 1.00, 3.60),
  townRiver: mood('#c8dcdc', '#689ac8', '#54604c', '#fff0d8', 1.00, 3.50),
  townDig: mood('#e2d0b0', '#7ca2c8', '#7a6648', '#ffeccc', 0.95, 3.70),
  townHurry: mood('#d8d4cc', '#74a0cc', '#6c645c', '#fff0dc', 1.00, 3.40),
  townSunset: mood('#f0b088', '#7484ac', '#64544c', '#ffb880', 0.90, 3.30),

  forestDusk: mood('#a884a0', '#4c5a8c', '#38382c', '#ffb89c', 0.95, 2.20),
  forestTwilight: mood('#5c5c8c', '#2c3a68', '#24281f', '#b8b8f0', 1.30, 2.00),
  forestEvening: mood('#3c4a78', '#1e2c52', '#1e241e', '#a8bcf8', 1.42, 2.00),
  forestNight: mood('#2a3c60', '#14213c', '#1a221c', '#a4bcff', 1.50, 2.00),
  forestDeepNight: mood('#22325a', '#101a34', '#161e1a', '#9cb6ff', 1.55, 1.95),

  meadowMorning: mood('#dce4cc', '#74a4d4', '#5a6438', '#ffeecc', 1.00, 3.60),
  meadowNoon: mood('#cfe0e6', '#5c94d0', '#5e683c', '#fff4de', 1.00, 3.80),
  meadowAfternoon: mood('#ecd8a8', '#7ca0c8', '#6a6238', '#ffe0a8', 0.95, 3.70),
  meadowGolden: mood('#f0bc80', '#7c90b8', '#6c5830', '#ffc480', 0.90, 3.60),
  meadowGrey: mood('#a8b2b8', '#7c8c9c', '#4c5448', '#e4ecf8', 1.15, 1.90),
  savannahMorning: mood('#f0d4a0', '#8cacc8', '#8a6a40', '#ffe0a8', 0.95, 3.70),
  savannahNoon: mood('#ecd8b4', '#74a0cc', '#94744a', '#fff0d0', 0.95, 4.00),
  savannahSunset: mood('#f09c6c', '#74749c', '#7c5438', '#ff9c5c', 0.90, 3.40),
  windy: mood('#b4c4d0', '#7090b4', '#505c44', '#e8f0fc', 1.10, 2.60),
  stormy: mood('#6c7c90', '#3c4a60', '#363e38', '#c4d4f0', 1.15, 1.70),
  dinoDay: mood('#c8d8c0', '#6c9cc0', '#505c34', '#fff0cc', 1.00, 3.60),
  dinoTall: mood('#d4dcb8', '#74a4c8', '#566034', '#fff0c8', 1.00, 3.60),
  dinoRiver: mood('#ecc898', '#7c98b8', '#6c5a38', '#ffd89c', 0.95, 3.60),
  dinoSea: mood('#c4dce4', '#5c98c8', '#5c6458', '#fff2d8', 1.00, 3.60),
  dinoEvening: mood('#a87c94', '#44507c', '#3c342c', '#ffa884', 0.95, 2.40),
  stationYard: mood('#e4d4b0', '#78a4cc', '#7c6c4c', '#ffeccc', 0.95, 3.70),
  launchDawn: mood('#ecac90', '#6c80ac', '#544844', '#ffc098', 0.92, 3.00),
  launchCount: mood('#7c6890', '#2c3460', '#342c30', '#ffb494', 1.00, 2.00),
  spaceBlue: mood('#16204a', '#080c20', '#10142c', '#fff6ea', 1.30, 3.00),
  moonGrey: mood('#1c2238', '#080a16', '#5c5c60', '#fff8f0', 1.10, 3.60),
  nebula: mood('#4a2458', '#140c2c', '#241430', '#ffe4e8', 1.35, 2.80),
  soil: mood('#d8bc90', '#8c9cac', '#5c4630', '#ffe8c4', 1.00, 3.00),
  rainy: mood('#9cacb4', '#6c7c88', '#404a40', '#dce8f4', 1.20, 1.80),
  spring: mood('#dce6d0', '#70a4d8', '#58683c', '#fff2d4', 1.00, 3.60),
  summer: mood('#d0e4ec', '#5494d4', '#5c6c3c', '#fff6e0', 1.00, 3.90),
  harvest: mood('#f0d49c', '#7ca0c8', '#746438', '#ffdc9c', 0.95, 3.80),
  playground: mood('#d0e2ec', '#5c98d4', '#64704c', '#fff4dc', 1.00, 3.80),
  seaside: mood('#c0ccd4', '#7c98b0', '#5c6458', '#f4f4fc', 1.10, 2.60),
  playroom: mood('#c89474', '#d8b898', '#6c4c38', '#ffdcb4', 0.95, 2.90),
  bedroom: mood('#2c3454', '#3c3c58', '#302820', '#ffcf98', 1.10, 1.90),
  hillside: mood('#ecd0c0', '#7ca4d0', '#5c6440', '#ffeed0', 1.00, 3.60),
} as const satisfies Record<string, LightMood>;
