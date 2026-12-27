/** The contract between the shared stage and every scene. */

export type Lang = 'en' | 'pt';
export type Text = Record<Lang, string>;
export type Rgb = readonly [number, number, number];
export type Ctx = CanvasRenderingContext2D;

/** Everything a scene needs to know about where it is being drawn. Sizes are in CSS pixels. */
export interface Stage {
  readonly w: number;
  readonly h: number;
  readonly dpr: number;
  /** True on wide screens, where the text covers the left part of the stage. */
  readonly wide: boolean;
  /** Horizontal centre of the free area, from 0 to 1. Put the subject here. */
  readonly cx: number;
  /** Colour of the glass plate on the old side. */
  readonly glass: Rgb;
  readonly lang: Lang;
  /** `home` is a preview: keep it light. `clip` is the saved video. */
  readonly where: 'home' | 'page' | 'clip';
  /** True when the visitor asked for reduced motion: show the final state, do not animate. */
  readonly still: boolean;
}

export interface Frame {
  /** Seconds since the scene was first seen. */
  readonly t: number;
  /** Position of the light band, from 0 to 1. */
  readonly p: number;
  /** Position of the light band in CSS pixels. */
  readonly x: number;
}

export interface SceneInstance {
  /** Called every frame, already clipped to the left of the band. */
  drawOld(g: Ctx, f: Frame): void;
  /** Called every frame, already clipped to the right of the band. */
  drawNew(g: Ctx, f: Frame): void;
  /** Called every frame over both sides, just under the band. */
  drawOver?(g: Ctx, f: Frame): void;
  /** Where the band goes by itself at second `t`. Without it, the band sways around `stage.cx`. */
  path?(t: number): number;
  /** Where the band rests under reduced motion. Defaults to `stage.cx`. */
  rest?: number;
  dispose?(): void;
}

/** Runs again on resize and on language change, so read sizes and language from `stage` only. */
export type SceneFactory = (stage: Stage) => SceneInstance | Promise<SceneInstance>;

export interface Table {
  head: Text[];
  rows: Text[][];
}

/** `src/scenes/<folder>/content.json`: every word on a module's page. */
export interface Content {
  /** `drawing` and `simulation` must carry a note, which shows on the stage. */
  kind: 'drawing' | 'simulation' | 'real';
  note?: Text;
  name: Text;
  question: Text;
  /** Two sentences or so that anyone understands. */
  lines: Text[];
  /** Hex colour of the glass plate. */
  glass: string;
  clipSeconds: number;
  /** What on the page is real and what is not. */
  real: Text;
  details?: { title: Text; text: Text[]; table?: Table }[];
  limits: Text[];
  /** `credit` is the sentence that the source asks for: official text, copied without changes and never translated. */
  sources: { label: Text; url: string; credit?: string }[];
}
