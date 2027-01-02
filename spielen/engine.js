// Gridolu Klassik: reine Spielregeln, übernommen aus Piece.swift, Board.swift, ScoreRules.swift und GameState.swift.
// Ohne Oberfläche, damit sich die Regeln einzeln testen lassen.
(function (root) {
  const SIZE = 8, GOLD = 90, COLORS = 7;
  const COMBO_WINDOW = 3, MAX_COMBO = 8, FEVER_MOVES = 3, GOLD_CHANCE = 8, DRY_MOVES = 5;
  const WORLDS = [
    { name: 'Nacht', from: 0 }, { name: 'Polarlicht', from: 1500 }, { name: 'Lava', from: 4000 },
    { name: 'Unterwasser', from: 8000 }, { name: 'Weltraum', from: 15000 },
  ];
  const SHAPES = [
    'X', 'XX', 'X/X', 'XXX', 'X/X/X', 'XXXX', 'X/X/X/X', 'XXXXX', 'X/X/X/X/X', 'XX/XX', 'XXX/XXX/XXX',
    'XX/X.', 'XX/.X', 'X./XX', '.X/XX',
    'XXX/X../X..', 'XXX/..X/..X', 'X../X../XXX', '..X/..X/XXX',
    'XXX/.X.', '.X./XXX', 'X./XX/X.', '.X/XX/.X',
    'XX./.XX', '.XX/XX.', 'X./XX/.X', '.X/XX/X.',
    'X./X./XX', '.X/.X/XX', 'XX/X./X.', 'XX/.X/.X', 'XXX/X..', 'XXX/..X', 'X../XXX', '..X/XXX',
  ].map(s => s.split('/').flatMap((row, r) => [...row].flatMap((x, c) => x === 'X' ? [[r, c]] : [])));
  const baseWeight = n => ({ 1: 3, 2: 5, 3: 6, 4: 3, 5: 3 })[n] || 2;

  const worldOf = score => WORLDS.reduce((w, x, i) => score >= x.from ? i : w, 0);
  const weight = (shape, pressure) => shape.length >= 4
    ? Math.floor(baseWeight(shape.length) * (2 + pressure) / 2) : baseWeight(shape.length);
  const dims = cells => ({ h: Math.max(...cells.map(c => c[0])) + 1, w: Math.max(...cells.map(c => c[1])) + 1 });

  const canPlace = (b, cells, r, c) => cells.every(([y, x]) => {
    const R = r + y, C = c + x;
    return R >= 0 && C >= 0 && R < SIZE && C < SIZE && b[R * SIZE + C] === null;
  });
  function spots(b, cells) {
    const { h, w } = dims(cells), out = [];
    for (let r = 0; r <= SIZE - h; r++) for (let c = 0; c <= SIZE - w; c++) if (canPlace(b, cells, r, c)) out.push([r, c]);
    return out;
  }
  function fullLines(b) {
    const n = [...Array(SIZE).keys()];
    return {
      rows: n.filter(r => n.every(c => b[r * SIZE + c] !== null)),
      cols: n.filter(c => n.every(r => b[r * SIZE + c] !== null)),
    };
  }
  function withPiece(b, cells, r, c, color) {
    const next = b.slice();
    for (const [y, x] of cells) next[(r + y) * SIZE + c + x] = color;
    return next;
  }
  const completes = (b, cells) => spots(b, cells).some(([r, c]) => {
    const l = fullLines(withPiece(b, cells, r, c, 0));
    return l.rows.length + l.cols.length > 0;
  });

  class Game {
    constructor(saved, rng = Math.random) {
      this.rng = rng;
      if (saved) Object.assign(this, JSON.parse(JSON.stringify(saved)));
      else {
        Object.assign(this, { board: Array(64).fill(null), score: 0, combo: 0, quiet: 0, fever: 0, maxCombo: 0, lines: 0, moves: 0, over: false });
        this.refill();
      }
    }
    save() {
      const { board, tray, score, combo, quiet, fever, maxCombo, lines, moves, over } = this;
      return { board, tray, score, combo, quiet, fever, maxCombo, lines, moves, over };
    }
    int(n) { return Math.floor(this.rng() * n); }
    pick(list) {
      const p = worldOf(this.score);
      let roll = this.int(list.reduce((s, x) => s + weight(x, p), 0));
      const cells = list.find(x => (roll -= weight(x, p)) < 0) || list[list.length - 1];
      return { cells, color: this.int(COLORS) };
    }
    refill() {
      const t = [0, 1, 2].map(() => this.pick(SHAPES));
      // Faire Teile: Jedes Teil passt für sich allein aufs Feld.
      t.forEach((p, i) => {
        if (spots(this.board, p.cells).length) return;
        const fit = SHAPES.filter(s => spots(this.board, s).length);
        if (fit.length) t[i] = this.pick(fit);
      });
      // Pechsträhnen-Schutz: ein Teil, das eine Linie schließen kann.
      if (this.quiet >= DRY_MOVES && !t.some(p => completes(this.board, p.cells))) {
        const help = SHAPES.filter(s => completes(this.board, s));
        if (help.length) t[this.int(3)] = this.pick(help);
      }
      if (this.int(100) < GOLD_CHANCE) t[this.int(3)].color = GOLD;
      this.tray = t;
    }
    fits(i) { const p = this.tray[i]; return !!p && spots(this.board, p.cells).length > 0; }
    get comboLeft() { return this.combo > 0 ? Math.max(COMBO_WINDOW - this.quiet, 0) : 0; }
    get filled() { return this.board.filter(x => x !== null).length; }

    place(i, r, c) {
      const p = this.tray[i];
      if (this.over || !p || !canPlace(this.board, p.cells, r, c)) return null;
      const before = this.score, fever = this.fever > 0;
      this.board = withPiece(this.board, p.cells, r, c, p.color);
      this.tray[i] = null;
      this.moves++;
      this.score += p.cells.length;
      const placed = p.cells.map(([y, x]) => (r + y) * SIZE + c + x);
      const l = fullLines(this.board), lines = l.rows.length + l.cols.length;
      const cleared = [];
      let points = 0, allClear = false, feverStart = false, gold = false, combo = this.combo;

      if (lines) {
        this.board.forEach((color, k) => {
          if (l.rows.includes(k >> 3) || l.cols.includes(k & 7)) cleared.push({ k, color });
        });
        for (const x of cleared) this.board[x.k] = null;
        this.combo = combo = Math.min(this.combo + 1, MAX_COMBO);
        this.maxCombo = Math.max(this.maxCombo, combo);
        this.quiet = 0;
        this.lines += lines;
        gold = cleared.some(x => x.color === GOLD);
        points = 10 * lines * lines * combo * (gold ? 2 : 1) * (fever ? 2 : 1);
        if (this.board.every(x => x === null)) { allClear = true; points += 300 + 100 * (combo - 1); }
        this.score += points;
        feverStart = this.tickFever();
      } else {
        if (fever) this.tickFever();
        if (++this.quiet >= COMBO_WINDOW) this.combo = 0;
      }
      const world = worldOf(this.score), newWorld = world > worldOf(before) ? world : null;
      const refilled = this.tray.every(x => !x);
      if (refilled) this.refill();
      this.over = ![0, 1, 2].some(k => this.fits(k));
      return { placed, cleared, rows: l.rows, cols: l.cols, lines, points, combo, allClear, feverStart, gold, newWorld, refilled };
    }
    // Fieber: bei Kombo ×8 drei Züge lang doppelte Punkte, danach kühlt die Kombo auf 0 ab.
    tickFever() {
      if (this.fever > 0) {
        if (--this.fever === 0) { this.combo = 0; this.quiet = 0; }
      } else if (this.combo >= MAX_COMBO) { this.fever = FEVER_MOVES; return true; }
      return false;
    }
  }
  root.Gridolu = { Game, SIZE, GOLD, WORLDS, SHAPES, COMBO_WINDOW, worldOf, weight, dims, canPlace, spots, fullLines, withPiece, completes };
})(typeof window === 'undefined' ? module.exports : window);
