/** A picture for a button, drawn on a 48 by 48 square. */
export interface Icon {
  readonly solid: string;
  readonly line?: string;
}

/** Chunky and rounded, like shapes pressed out of dough. */
export const ICONS = {
  next: { solid: '', line: 'M18 11 L31.500 24 L18 37' },
  back: { solid: '', line: 'M30 11 L16.500 24 L30 37' },
  home: { solid: 'M21.300 8.400a4 4 0 0 1 5.400 0L40.500 21a2.900 2.900 0 0 1-2 5H37v11.500A3.500 3.500 0 0 1 33.500 41H28.500V32.500a2.500 2.500 0 0 0-2.500-2.500h-4a2.500 2.500 0 0 0-2.500 2.500V41H14.500A3.500 3.500 0 0 1 11 37.500V26H9.500a2.900 2.900 0 0 1-2-5z' },
  fill: { solid: '', line: 'M11 19 V11 H19 M29 11 H37 V19 M37 29 V37 H29 M19 37 H11 V29' },
  shrink: { solid: '', line: 'M19 10 V19 H10 M38 19 H29 V10 M29 38 V29 H38 M10 29 H19 V38' },
  soundOn: { solid: 'M22.300 9.800c1.800-1.500 4.200-.4 4.200 1.800v24.800c0 2.200-2.400 3.300-4.200 1.800L14.500 31.500H10A3.500 3.500 0 0 1 6.500 28v-8a3.500 3.500 0 0 1 3.500-3.500h4.500z', line: 'M32 18.500a7.500 7.500 0 0 1 0 11M37 13a15 15 0 0 1 0 22' },
  soundOff: { solid: 'M22.300 9.800c1.800-1.500 4.200-.4 4.200 1.800v24.800c0 2.200-2.400 3.300-4.200 1.800L14.500 31.500H10A3.500 3.500 0 0 1 6.500 28v-8a3.500 3.500 0 0 1 3.500-3.500h4.500z', line: 'M32.500 19l9.500 10M42 19l-9.500 10' },
} as const satisfies Record<string, Icon>;
