/** The contract between the shared stage and every scene. */

export type Lang = 'en' | 'pt';
export type Text = Record<Lang, string>;
export type Rgb = readonly [number, number, number];
export type Ctx = CanvasRenderingContext2D;

/** Everything a scene needs to know about where it is being drawn. Sizes are in CSS pixels. */
export interface Stage {
  /** Which example to draw: the name of its file in `examples/`. */
  readonly example: string;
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
  /** `home` is a small card with no controls: keep it light. `clip` is the saved video. */
  readonly where: 'home' | 'page' | 'clip';
  /** True when the visitor asked for reduced motion: show the final state, do not animate. */
  readonly still: boolean;
  /** Where a scene may put a control of its own. Take it out again in `dispose`. Null when there is no page around. */
  readonly host: HTMLElement | null;
  /**
   * The row of buttons inside "How do we know?", next to "Save video". Anything that is not the picture, the sentence or the
   * seal goes here. Use the class `pill`, and take it out again in `dispose`. Null on cards and in the video.
   */
  readonly tools: HTMLElement | null;
  /** Under reduced motion nothing paints by itself: call this when something of the scene's own changes. */
  readonly repaint: () => void;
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

/**
 * `known`: other people had already found it. `candidate`: it is on no list we know of.
 * `possible-error`: a published number does not add up.
 */
export type Seal = 'known' | 'candidate' | 'possible-error';

/** `src/scenes/<folder>/content.json`: what belongs to the whole page. */
export interface ModuleContent {
  name: Text;
  /** The question of the card on the home page. */
  question: Text;
  /** Names of the files in `examples/`, in the order of the parade. The first one is also the card on the home page. */
  examples: string[];
  /** The scoreboard. Candidates and confirmations are counted from `claims/` when the site is built. */
  hunt: {
    /** How many were searched for something new. Zero is fine. Tests on known things do not count. */
    searched: number;
    /** What was counted: "planets", "pieces of sky". It comes right after the number. */
    what: Text;
    /** Path in the repository of the table with everything that was searched. */
    record: string;
  };
}

/** `src/scenes/<folder>/examples/<name>.json`: one screen of the parade. */
export interface Example {
  /** The only sentence on the screen, up to 90 characters. */
  phrase: Text;
  seal: Seal;
  /** For anything that is not `known`: the id of its file in `claims/`. */
  claim?: string;
  /** `drawing` and `simulation` must carry a note, which shows on the picture. */
  kind: 'drawing' | 'simulation' | 'real';
  note?: Text;
  /** Its group, like `strange-moon`, so that two alike do not open the page on days in a row. See docs/daily.md. */
  idea?: string;
  /** Hex colour of the glass plate. */
  glass: string;
  /** Length of the saved video, and how long "just watch" stays here. */
  clipSeconds: number;

  /* The rest opens with "How do we know?" */
  /** Two sentences or so that anyone understands. */
  story: Text[];
  /** The numbers. */
  details?: { title: Text; text: Text[]; table?: Table }[];
  /** What on the screen is real and what is not. */
  real: Text;
  limits: Text[];
  /** `credit` is the sentence that the source asks for: official text, copied without changes and never translated. */
  sources: { label: Text; url: string; credit?: string }[];
}
