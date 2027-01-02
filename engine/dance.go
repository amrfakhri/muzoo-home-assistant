package main

import (
	"math"
	"math/rand"
	"strings"
	"time"
)

const (
	beat0   = .5 // when the music's first beat is
	beatLen = .5
	beats   = 14.0
)

type spring struct{ x, v float64 }

func (s *spring) to(t, k, d, dt float64) { s.v += ((t-s.x)*k - s.v*d) * dt; s.x += s.v * dt }

type bit struct {
	x, y, vx, vy, rot, vr, ph, vp, w, h float64
	c                                   uint32
	front                               bool
	s                                   *sprite // a picture instead of paper
	g, age, life                        float64
}

type letter struct {
	s        *sprite
	x, y, at float64
	f        *font
	k        float64
	till     float64 // gone by then, 0 stays
}

type show struct {
	a      *assets
	c      *canvas
	sc     *scene
	glad   bool    // eyes closed with joy
	wide   float64 // eyes wide open
	sleepy float64
	spin   float64 // a turn around the middle
	brow   float64 // 1 worried, -1 stern
	yawn   float64
	calm   bool    // eyes gently closed
	over   float64 // when the prayer was told to come to its end
	pos    station // where it is now, and was then
	from   station
	browA  spring
	browK  spring
	went   bool // the clock has gone already
	eye    spring
	rnd    *rand.Rand
	t      float64
	clock  string
	moves  [3]int
	in     [2]float64 // where the feet are

	y                                          float64 // off the floor, pixels
	vy                                         float64
	x, q, rz, l, r, yaw, ex, ey, zoom, bend, g spring
	bow                                        spring // rolls forward: 1 has the face on the floor
	bits                                       []bit
	burst                                      int
	words                                      []letter
	coin                                       spring
	poke                                       float64 // when Zuzu was last tapped
	px, py                                     float64
	blink                                      float64
	wink                                       int // 1 the left eye, 2 the right one
	mood                                       string
	lean                                       float64 // which side the hand is on, -1 to 1
	fx, fy, ft                                 float64 // the finger, and when it last moved
	asks                                       []*button
	held                                       float64 // how much of the coin is seen, and in which hand
	by, coins                                  int
	poked                                      float64 // when a touch chose nothing
	behind                                     bool    // the hands are behind the back
}

// button is one answer below the words.
type button struct {
	name       string
	s          *sprite
	x, y, w, h float64 // from its left top corner
	words      []letter
	push       spring
	down       bool
}

func newShow(a *assets, c *canvas, sc *scene, head, detail string, now time.Time, seed int64) *show {
	s := &show{a: a, c: c, sc: sc, rnd: rand.New(rand.NewSource(seed)), clock: now.Format("3:04"), poke: -9, blink: 9.2}
	s.in = [2]float64{576 + a.Floor[0], 117 + a.Floor[1]}
	r := a.Rest
	s.q.x, s.rz.x, s.l.x, s.r.x, s.zoom.x = r["q"], -r["rz"], r["l"], r["r"], 1
	s.eye.x = 1
	s.moves = [3]int{0, 1, 2}
	s.rnd.Shuffle(3, func(i, j int) { s.moves[i], s.moves[j] = s.moves[j], s.moves[i] })
	switch s.mood = a.mode; s.mood {
	case "sleepy":
		s.eye.x = 1 - half
	case "worried":
		s.browK.x, s.browA.x = 1, 1
	}
	s.layout(head, detail)
	s.ask(sc.ask)
	return s
}

const half = .55 // how far the eyes of a sleepy Zuzu are shut

// ask puts answers under the words: "Done|Later".
func (s *show) ask(list string) {
	x := 74.0
	for i, n := range strings.Split(list, "|") {
		if n = strings.TrimSpace(n); n == "" || i > 2 {
			continue
		}
		const h, k = 84, .5
		f := s.a.fonts["big"]
		w := f.width(n, k)
		b := &button{name: n, x: x, y: 692, w: math.Ceil(w) + 76, h: h}
		b.push.x = 0
		col := uint32(0xf0603f)
		if i > 0 {
			col = 0x2a6f70
		}
		b.s = pill(int(b.w), h, col)
		at := -w / 2
		for _, r := range n {
			g := f.Glyphs[string(r)]
			if r != ' ' && f.glyph[r] != nil {
				b.words = append(b.words, letter{s: f.glyph[r], x: at + g[2]*k/2, f: f, k: k})
			}
			at += g[2] * k
		}
		s.asks = append(s.asks, b)
		x += b.w + 24
	}
}

func (s *show) buttons(t, out float64) {
	for i, b := range s.asks {
		u := t - .5 - .12*float64(i)
		if u <= 0 || out >= 1 {
			continue
		}
		k := (1 - math.Exp(-u*8)*math.Cos(u*13)) * (1 - .07*b.push.x)
		x, y := b.x+b.w/2, b.y+b.h/2+40*out
		al := math.Min(1, u*8) * (1 - out)
		w := warp{x: x, y: y, zoom: k, sx: 1, sy: 1}
		s.c.part(b.s, place{float64(b.s.w) / 2, float64(b.s.h) / 2, 0, 0, 1, 1, 0, al}, w)
		for _, l := range b.words {
			s.c.part(l.s, place{float64(l.s.w) / 2, float64(l.s.h) / 2, l.x, 1, l.k, l.k, 0, al}, w)
		}
	}
}

// feel is a finger that rests on the glass or moves over it.
func (s *show) feel(x, y float64) {
	s.fx, s.fy, s.ft = x, y, s.t
}

func (f *font) width(t string, k float64) (w float64) {
	for _, r := range t {
		w += f.Glyphs[string(r)][2] * k
	}
	return
}

// layout sets the words on the left, a letter at a time: the headline, then the details under it.
func (s *show) layout(head, detail string) {
	const left, room = 74.0, 500.0
	at, y := .75, 318.0
	if s.sc.tap {
		at = .12
	}
	if s.sc.look > 0 {
		at = s.sc.look + .05
	}
	small := .92
	if s.sc.name != "sale" {
		small = 1.04
	}
	pieces := func(t string, f *font, k, room float64) (out []string) { // keep "SAR 99.99" on one line where it fits
		for _, p := range strings.SplitAfter(t, " · ") {
			if p = strings.TrimSpace(p); strings.Contains(t, " · ") && f.width(p, k) <= room {
				out = append(out, p)
			} else {
				out = append(out, strings.Fields(p)...)
			}
		}
		return
	}
	set := func(t string, f *font, k, gap float64, lines int) {
		t = strings.Map(func(r rune) rune {
			if _, ok := f.Glyphs[string(r)]; ok {
				return r
			}
			return -1
		}, strings.Join(strings.Fields(t), " "))
		if t == "" {
			return
		}
		var rows []string
		for ; ; k *= .94 { // smaller until it fits
			rows = nil
			wide := false
			for _, w := range pieces(t, f, k, room) {
				wide = wide || f.width(w, k) > room
				if n := len(rows); n > 0 && f.width(rows[n-1]+" "+w, k) <= room {
					rows[n-1] += " " + w
				} else {
					rows = append(rows, w)
				}
			}
			if !wide && len(rows) <= lines || k < .3 {
				break
			}
		}
		for _, row := range rows {
			x := left
			for _, r := range strings.TrimSuffix(row, " ·") {
				g := f.Glyphs[string(r)]
				if r != ' ' {
					s.words = append(s.words, letter{f.glyph[r], x + g[2]*k/2, y + f.Base*k*.7, at, f, k, 0})
				}
				x += g[2] * k
				at += .028
			}
			y += float64(f.H) * k * gap
		}
	}
	if s.sc.img != "" {
		g := load(s.sc.img)
		k := math.Min(.95, room/float64(g.w))
		f := s.a.fonts["big"]
		s.words = append(s.words, letter{g, left + float64(g.w)*k/2, y + f.Base*k*.7, at - .2, f, k, 0})
		if s.sc.name != "eid" {
			return
		}
		head, y, at = "", y+float64(f.H)*k*.95, 1.5
	}
	if s.sc.look > 0 { // while it looks around
		y0, at0 := y, at
		at = .3
		set("Let me see...", s.a.fonts["big"], .92, .78, 2)
		for i := range s.words {
			s.words[i].till = s.sc.look
		}
		y, at = y0, at0
	}
	set(head, s.a.fonts["big"], .92, .78, 2)
	y += 26
	if s.sc.name == "sale" {
		at = math.Max(at, 1.9)
	}
	lines := 3
	if s.sc.ask != "" { // room for the buttons
		lines, small = 2, .96
	}
	set(detail, s.a.fonts["small"], small, .84, lines)
}

var paper = []uint32{0xffd34d, 0xff5a3c, 0xff8fb8, 0x7fd8ff, 0xfff0dd, 0x7be0a8}

func (s *show) pop(n int, x, y, dir, spread, speed float64) {
	for i := 0; i < n; i++ {
		a, v := dir+(s.rnd.Float64()-.5)*spread, speed*(.45+.65*s.rnd.Float64())
		s.bits = append(s.bits, bit{x: x, y: y, vx: math.Cos(a) * v, vy: math.Sin(a) * v, rot: s.rnd.Float64() * 6, vr: (s.rnd.Float64() - .5) * 9,
			ph: s.rnd.Float64() * 6, vp: 5 + s.rnd.Float64()*9, w: 7 + s.rnd.Float64()*5, h: 4.5 + s.rnd.Float64()*4, c: paper[s.rnd.Intn(len(paper))], front: s.rnd.Intn(5) < 2})
	}
}

// on tells whether a finger is on Zuzu.
func (s *show) on(x, y float64) bool { return math.Hypot(x-s.in[0]-s.x.x, y-(s.in[1]-200)) < 260 }

// tap is a finger on the glass: Zuzu jumps and giggles, and paper flies from the finger.
func (s *show) tap(x, y float64) {
	if s.t-s.poke < .35 || s.t > s.sc.leave-.6 {
		return
	}
	s.poke, s.px, s.py = s.t, x, y
	if !s.sc.sad && !s.sc.mild { // no party for a worry
		s.pop(22, x, y, -math.Pi/2, 4.5, 520)
	}
	if s.on(x, y) {
		s.q.v -= 5
		if s.y < 4 {
			s.vy = 520
		}
	}
}

// fall is the way down from a jump that a tap, or the end of a dance, left Zuzu in.
func (s *show) fall(dt float64) bool {
	if s.y <= 0 && s.vy == 0 {
		return false
	}
	s.y += s.vy * dt
	s.vy -= 2600 * dt
	if s.y <= 0 {
		s.y, s.vy = 0, 0
		s.q.v -= 3
	}
	return true
}

func ease(t float64) float64 { t = math.Max(0, math.Min(1, t)); return t * t * (3 - 2*t) }

func (s *show) loud(t float64) float64 {
	if i := int(t * 100); i >= 0 && i < len(s.a.mouth) {
		return s.a.mouth[i]
	}
	return 0
}

func (s *show) step(dt float64) {
	s.t += dt
	t := s.t
	b := (t - beat0) / beatLen
	n := int(math.Floor(b))
	p := b - math.Floor(b)
	sgn := 1.0
	if n%2 != 0 {
		sgn = -1
	}
	r := s.a.Rest
	// what Zuzu would like to do now
	x, q, rz, l, rr, yaw, zoom := 0.0, 1+.012*math.Sin(t*2.1), .012*math.Sin(t*1.05), r["l"]+.07*math.Sin(t*2.1), r["r"]+.07*math.Sin(t*2.1+.4), .0, 1.0
	ex, ey, bow := 0.0, 0.0, 0.0
	jump := func(h, len, p float64) { // up and down within len beats, feet down for the first part
		const down = .2
		if p < down {
			s.y, q = 0, .88
		} else {
			u := (p - down) / (1 - down)
			s.y = 4 * h * u * (1 - u)
			q = 1 + .09*math.Abs(1-2*u)
		}
		s.vy = 0
	}
	leave, settle, sale := s.sc.leave, s.sc.settle, s.sc.name == "sale"
	busy := b > 0 && t < settle
	s.glad, s.calm, s.wide, s.sleepy, s.spin, s.brow, s.yawn = false, false, 0, 0, 0, 0, 0
	s.held, s.behind, s.wink = 0, false, 0
	to := 0.0
	if s.ft > 0 && t-s.ft < .5 {
		to = math.Max(-1, math.Min(1, (s.fx-s.in[0])/200))
	}
	s.lean += (to - s.lean) * math.Min(1, dt*7)
	switch {
	case !sale && (t < settle || s.sc.sad || s.sc.mild):
		o := pose{x, q, rz, l, rr, yaw, ex, ey, 1, 0, 0, 0}
		if busy {
			o.zoom = 1.04
		}
		s.perform(&o, t, b)
		x, q, rz, l, rr, yaw, ex, ey, zoom = o.x, o.q, o.rz, o.l, o.r, o.yaw, o.ex, o.ey, o.zoom
		s.spin, bow = o.spin, o.bow
		if t < settle || s.sc.sad && t < leave {
			s.y, s.vy = o.y, 0
			break
		}
		s.fall(dt)
		if t > leave-1.3 && t < leave && !s.sc.sad && !s.sc.mild {
			rr = 2.5 + .38*math.Sin(t*13)
		}
	case sale && t < beat0: // sees the coin, then gets low for the first jump
		ex, ey = -.9, -.8
		q = 1.04 - .2*ease((t-.18)/.3)
		l, rr = .8, .8
	case sale && b < beats:
		zoom = 1.05
		m := 3
		if b < 12 {
			m = s.moves[n/4]
		}
		w := math.Sin(b * math.Pi * 2)
		switch m {
		case 0: // hops with both hands up
			jump(74, 1, p)
			l, rr = 2.5+.45*w, 2.5-.45*w
			rz = .09 * sgn
		case 1: // steps from side to side, the hand of that side up
			jump(30, 1, p)
			x, rz = 48*sgn, .17*sgn
			yaw = .7 * sgn
			l, rr = 1.2-1.3*sgn, 1.2+1.3*sgn
			ex = .6 * sgn
		case 2: // the twist
			jump(20, 1, p)
			yaw = math.Sin(b * math.Pi * 2)
			rz = .13 * math.Sin(b*math.Pi*2+.6)
			x = 20 * math.Sin(b*math.Pi)
			l, rr = 1.5+.5*w, 1.5-.5*w
		case 3: // one great jump that lands on the last beat
			jump(128, 2, (b-12)/2)
			l, rr = 2.75+.25*math.Sin(b*20), 2.75-.25*math.Sin(b*20)
			rz = .1 * math.Sin((b-12)*math.Pi)
		}
	default:
		if s.fall(dt) {
			q = 1.05
		}
		if t < leave {
			ex, ey = -.75*ease((math.Sin((t-settle)*1.1)-.2)*4), -.1 // reads the words, looks back at you
			yaw = ex * .5
			if u := t - settle - .7; u > 0 && u < 2.4 || t > leave-1.3 { // waves
				rr = 2.5 + .38*math.Sin(t*13)
				rz += .05
			}
		}
	}
	if u := t - s.poke; u < 1.2 && t >= settle {
		l, rr = 2+.4*math.Sin(t*17), 2-.4*math.Sin(t*17)
		rz = .07 * math.Sin(t*17)
	}
	if u := t - s.poke; u < 1.4 {
		ex, ey = math.Max(-1, math.Min(1, (s.px-s.in[0])/300)), math.Max(-1, math.Min(1, (s.py-s.in[1]+190)/200))
	}
	if s.ft > 0 && t-s.ft < .8 && t < leave && s.sc.name != "grumpy" && s.sc.name != "dizzy" { // looks at the finger
		ex, ey = math.Max(-1, math.Min(1, (s.fx-s.in[0])/300)), math.Max(-1, math.Min(1, (s.fy-s.in[1]+190)/200))
	}
	if t > leave {
		bow = 0
	}
	if t > leave && s.sc.then == "" { // exactly as on the home screen
		e := ease((t - leave) / .5)
		at := func(v *float64, to float64) { *v += (to - *v) * e }
		at(&q, r["q"])
		at(&rz, -r["rz"])
		at(&l, r["l"])
		at(&rr, r["r"])
		at(&yaw, 0)
		at(&x, 0)
		zoom += (1 - zoom) * e
		at(&ex, 0)
		at(&ey, 0)
		s.sleepy *= 1 - e
		if s.mood == "sleepy" {
			s.sleepy += half * e
		}
	}
	settled(t, &l, &rr, &q)
	s.x.to(x, 150, 17, dt)
	s.q.to(q, 700, 30, dt)
	s.q.x = math.Max(.76, math.Min(1.2, s.q.x))
	s.rz.to(rz, 190, 17, dt)
	s.l.to(l, 210, 17, dt)
	s.r.to(rr, 210, 17, dt)
	s.yaw.to(yaw, 170, 18, dt)
	s.ex.to(ex, 380, 32, dt)
	s.ey.to(ey, 380, 32, dt)
	s.bow.to(bow, 60, 14, dt)
	s.zoom.to(zoom, 30, 11, dt)
	s.bend.to(-s.x.v*.05-s.rz.v*9, 260, 11, dt) // the top of the fur comes after the rest
	if t > leave || t-s.poke < 1.2 {            // the feeling lets go
		s.brow, s.yawn, s.wide = 0, 0, 0
		if t > leave && s.mood == "worried" {
			s.brow = 1
		}
	}
	for _, b := range s.asks {
		k := 0.0
		if b.down {
			k = 1
		}
		b.push.to(k, 900, 34, dt)
	}
	open := 0.0
	if sale && busy || s.glad || t-s.poke < 1.2 {
		open = .45
	}
	if s.wide > 0 {
		open = .8
	}
	s.browK.to(math.Min(1, math.Abs(s.brow)*2), 220, 28, dt)
	if s.brow != 0 {
		s.browA.to(s.brow, 260, 28, dt)
	}
	open = math.Max(open, s.yawn)
	s.eye.to(1+.17*s.wide-s.sleepy, 260, 26, dt)
	s.g.to(math.Max(open, s.loud(t-.06)), 900, 50, dt)

	switch {
	case !sale:
	case s.burst == 0 && t > .42:
		s.pop(60, -10, 790, -1.1, .8, 3100)
		s.pop(60, W+10, 790, -math.Pi+1.1, .8, 3100)
		s.burst++
	case s.burst == 1 && b > 6:
		for i := 0; i < 55; i++ { // a light rain from above
			s.pop(1, s.rnd.Float64()*W, -20-420*s.rnd.Float64(), math.Pi/2, 1, 150)
		}
		s.burst++
	case s.burst == 2 && b >= beats:
		s.pop(80, s.in[0], s.in[1]-60, -math.Pi/2, 2.6, 1500)
		s.burst++
		s.q.v -= 4
	}
	k := s.bits[:0]
	for _, c := range s.bits {
		if c.s != nil {
			c.age += dt
			c.vy += c.g * dt
			c.ph += c.vp * dt
			c.x += (c.vx + 30*math.Sin(c.ph)) * dt
			c.y += c.vy * dt
			if c.age < c.life {
				k = append(k, c)
			}
			continue
		}
		c.vy += 1050 * dt
		d := math.Exp(-2.3 * dt)
		c.vx *= d
		if c.vy > 0 {
			d = math.Exp(-6 * dt)
		}
		c.vy *= d
		c.x += (c.vx + 40*math.Sin(c.ph*.6)) * dt
		c.y += c.vy * dt
		c.rot += c.vr * dt
		c.ph += c.vp * dt
		if c.y < H+20 {
			k = append(k, c)
		}
	}
	s.bits = k
	to = 0.0
	if t > .12+s.sc.look && t < leave || !sale && t >= leave {
		to = 1
	}
	s.coin.to(to, 60, 9, dt)
	if t > s.blink+.16 {
		s.blink = t + 1.6 + 2.5*s.rnd.Float64()
	}
}

func (s *show) paint(front bool) {
	for _, c := range s.bits {
		if c.front != front {
			continue
		}
		if c.s != nil {
			u := c.age / c.life
			k := c.w * math.Min(1, c.age*7)
			s.c.part(c.s, place{float64(c.s.w) / 2, float64(c.s.h) / 2, c.x, c.y, k, k, .15 * math.Sin(c.ph), math.Min(1, (1-u)*3)}, warp{zoom: 1, sx: 1, sy: 1})
			continue
		}
		f := math.Cos(c.ph) // turning over: thinner, and lighter or darker
		l := uint32(150 + 105*math.Abs(f))
		s.c.rect(c.x, c.y, c.w, math.Max(1, c.h*math.Abs(f)), c.rot, scale(c.c, l), 1)
	}
}

func (s *show) draw() {
	a, c, t := s.a, s.c, s.t
	in := ease(t / .6)
	if s.went {
		in = 1
	}
	c.bg = a.room(in * (1 - ease((t-s.sc.leave)/.7)))
	leave, settle, sale := s.sc.leave, s.sc.settle, s.sc.name == "sale"
	none := warp{zoom: 1, sx: 1, sy: 1}
	// the clock goes as the words come, and comes back at the end
	first := 1 - ease(t/.3)
	if s.went {
		first = 0
	}
	if o := math.Max(first, ease((t-leave-.45)/.45)); o > 0 {
		x := 77.0
		for _, d := range s.clock {
			g := a.digit[d]
			c.part(g, place{0, 0, x, 200 - 18*(1-o), 1, 1, 0, o}, none)
			x += float64(g.w) - 6
		}
	}
	out := ease((t - leave) / .4)
	if s.sc.name == "flight" {
		s.clouds(t, out)
	}
	s.weather(false)
	s.paint(false)
	if v := s.coin.x; !sale {
		s.prop(t, v, out)
	} else if v > .02 {
		i := int(t*float64(a.Coin.N)*1.05) % a.Coin.N
		if t < settle { // spins fast at first
			i = int(t*float64(a.Coin.N)*1.9) % a.Coin.N
		}
		g := a.coin[i]
		y := 205 + (1-v)*640 + 7*math.Sin(t*2.4)
		if t > leave {
			y = 205 - 420*out
		}
		c.part(g, place{float64(g.w) / 2, float64(g.h) / 2, 165, y, .82, .82, 0, 1}, none)
		if t > .9 {
			for i := 0; i < 5; i++ { // glints around it
				ph := t*.8 + float64(i)*.37
				u := ph - math.Floor(ph)
				w := float64(i)*2.4 + math.Floor(ph)*1.7
				k := math.Sin(u * math.Pi)
				c.part(a.star, place{32, 32, 165 + math.Cos(w)*92, y + math.Sin(w)*84, k * .7, k * .7, 0, k * (1 - out)}, none)
			}
		}
	}
	for i, w := range s.words {
		u := t - w.at
		if u <= 0 {
			continue
		}
		out := out
		if w.till > 0 {
			out = ease((t - w.till + .2) / .2)
		}
		k := 1 - math.Exp(-u*9)*math.Cos(u*17) // springs in
		y := w.y - 5*math.Max(0, math.Sin((t-beat0)/beatLen*math.Pi*2-float64(i)*.35))*ease((settle-t)*2)
		c.part(w.s, place{float64(w.s.w) / 2, w.f.Base*.7 + 1, w.x, y - 26*out, w.k * k, w.k * k, 0, math.Min(1, u*9) * (1 - out)}, none)
	}

	s.buttons(t, out)

	z := s.zoom.x
	w := warp{s.in[0] + s.x.x, s.in[1] - s.y*z, z, 1 / math.Sqrt(s.q.x), s.q.x, s.rz.x, s.bend.x}
	if s.spin != 0 { // the feet go around the middle
		const mid = 205
		w.x += mid * z * math.Sin(s.spin) * -1
		w.y += mid * z * (math.Cos(s.spin) - 1)
		w.rot += s.spin
	}
	s.smoky(t, out)
	w = s.floats(w)
	s.beside(t, out)
	far := 1 - math.Min(.55, s.y/230)
	c.part(a.shade, place{100, 20, 0, 0, 193 / 100. * far * w.sx, 30 / 20. * far, 0, 1.0 * far}, warp{s.in[0] + s.x.x, s.in[1] + 5, z, 1, 1, 0, 0})
	K := 1 / a.K
	put := func(n string, dx, dy, sx, sy, rot float64) {
		p := a.Parts[n]
		px, py := p.Pivot[0], p.Pivot[1]
		c.part(a.pic[n], place{px*a.K - p.X, py*a.K - p.Y, px - a.Floor[0] + dx, py - a.Floor[1] + dy, K * sx, K * sy, rot, 1}, w)
	}
	arms := func() {
		put("arm0", 0, 0, 1, 1, s.l.x-a.Parts["arm0"].Angle)
		put("arm1", 0, 0, 1, 1, a.Parts["arm1"].Angle-s.r.x)
	}
	if !s.grown(t, out, w) {
		s.umbrella(t, out, w)
		if s.behind {
			arms()
		}
		s.limbs(false, w)
		put("body", 0, 0, 1, 1, 0)
		s.limbs(true, w)
		yaw, nod := s.yaw.x, s.ey.x*4+92*s.bow.x
		fx := yaw * 34
		put("cheeks", fx*.9, nod, 1-.05*math.Abs(yaw), 1, 0)
		glad := s.glad || t-s.poke < .9
		if sale {
			bar := int(math.Max(0, t-beat0) / beatLen / 4)
			glad = glad || t > beat0 && t < settle+.25 && (bar > 2 || s.moves[bar] == 0)
		}
		bl := 1.0
		if u := math.Abs(t-s.blink-.08) / .08; u < 1 {
			bl = math.Max(.08, u)
		}
		for i, e := range []string{"0", "1"} {
			side := float64(i*2 - 1)
			thin := 1 - .16*math.Max(0, yaw*side) // the eye that turns away is narrower
			if s.mood == "hot" {                  // behind the sunglasses
				continue
			}
			if s.calm && t < leave {
				put("glad"+e, fx, nod+6, thin*.92, -.8, 0)
			} else if glad {
				put("glad"+e, fx, nod, thin, 1, 0)
			} else {
				put("eye"+e, fx+s.ex.x*9, nod+s.ey.x*5, thin*(1+.5*math.Max(0, s.eye.x-1)), bl*s.eye.x, 0)
			}
		}
		if k := s.browK.x; k > .03 {
			for i, e := range []string{"0", "1"} {
				p, side := a.Parts["eye"+e], float64(i*2-1)
				c.part(a.brow, place{42, 15, p.Pivot[0] - a.Floor[0] + fx, p.Pivot[1] - a.Floor[1] + nod - 58 - 9*s.wide, .72, .72, side * .36 * s.browA.x, k}, w)
			}
		}
		home := t > leave+.25 || t < .15 && !s.went // the mouth of the home screen
		if s.bow.x > .6 {                           // the mouth is out of sight
		} else if home && s.mood == "worried" {
			put("m_frown", fx, nod, 1, 1, 0)
		} else if home && s.mood == "excited" {
			put("m_grin", fx*1.05, nod, .89, .98, 0)
		} else if g := s.g.x; s.sc.sad && t < leave && t-s.poke > 1.2 {
			if s.wide > .9 && g < .3 {
				put("m_o", fx, nod, .9, .7, 0)
			} else if t < .25 {
				put("m_smile", fx, nod, 1, 1-t*3, 0)
			} else if g > .07 {
				put("m_o", fx, nod, .75+.35*g, .35+.75*g, 0)
			} else {
				put("m_frown", fx, nod, 1, 1, 0)
			}
		} else if s.wide > 0 || s.yawn > .1 {
			put("m_o", fx*1.05, nod, 1.1, 1.15, 0)
		} else if g > .07 {
			put("m_grin", fx*1.05, nod, (1-.12*g)*(1-.06*math.Abs(yaw)), .28+.78*g, 0)
		} else {
			put("m_smile", fx*1.05, nod, 1, 1, 0)
		}
		if g := a.bow; g != nil && s.bow.x < .6 {
			p := a.at["bow"]
			c.part(g, place{float64(g.w) / 2, float64(g.h) / 2, (p[0]+p[2])/2 - a.Floor[0] + fx*.5, (p[1]+p[3])/2 - a.Floor[1] + nod*.5, finer, finer, 0, festive(s, t, out)}, w)
		}
		if g := a.cap; g != nil {
			p := a.at[outfits[a.suit][0]]
			al := 1.0
			if s.sc.sad || s.sc.name == "pray" { // no party now
				al = math.Min(1, 1-ease(t/.5)+out)
			}
			c.part(g, place{float64(g.w) / 2, float64(g.h), (p[0]+p[2])/2 - a.Floor[0] + fit[0], p[3] - a.Floor[1] + fit[1], finer * fit[2], finer * fit[2], fit[3], al}, w)
		}
		if g := a.worn; g != nil && !(a.suit != "" && s.mood == "cold") { // the hat, or the sunglasses
			dx, dy := 0.0, 0.0
			if s.mood == "hot" {
				dx, dy = fx, nod
			}
			c.part(g, place{0, 0, a.wornAt[0] - a.Floor[0] + dx, a.wornAt[1] - a.Floor[1] + dy, 1, 1, 0, 1}, w)
		}
		if s.sc.name == "dizzy" && t < leave+.4 { // stars go round its head
			al := math.Min(1, t*4) * (1 - ease((t-leave+.3)/.4))
			for i := 0; i < 5; i++ {
				u := t*4.2 + float64(i)*2*math.Pi/5
				k := .62 + .2*sin(u)
				c.part(a.star, place{32, 32, 165 * math.Cos(u), -395 + 34*sin(u), k, k, t * 3, al}, w)
			}
		}
		if !s.behind {
			arms()
		}
	}
	s.atop(w)
	s.paint(true)
	s.weather(true)
}

// prop is the alert's own thing, beside the words.
func (s *show) prop(t, v, out float64) {
	if t > s.sc.leave {
		v = 1 // up and away, not back down
	}
	if v <= .02 || len(s.a.prop) == 0 {
		return
	}
	a := s.a
	n := len(a.prop)
	i := int(t*11) % n
	g := a.prop[i]
	x, y, kx, ky, rot := 180.0, 205+(1-v)*520+6*math.Sin(t*2.4), 1.08, 1.08, 0.0
	switch s.sc.name {
	case "relief": // closes, and stays shut
		kx, ky = .92, .92
		g = a.prop[min(n-1, int(t*11))]
	case "helper": // rings for attention
		if b := (t - beat0) / beatLen; b > 0 && b < 6 {
			rot = .1 * math.Sin(t*22) * math.Max(0, 1-2*frac(b/2))
		}
	case "door":
		kx, ky = .92, .92
		if t < 1.6 {
			g = a.prop[int(t*22)%n]
		}
	case "flight":
		var k float64
		x, y, k, rot = s.plane(t)
		kx, ky = k, math.Abs(k)
		if t > 4.6 {
			y += 6 * math.Sin((t-4.6)*2.4)
		}
		if t > s.sc.leave { // and off it goes
			u := t - s.sc.leave
			x, y, rot = x+900*u*u*2, y-420*u*u*2, -.35*math.Min(1, u*4)
		}
		s.c.part(g, place{float64(g.w) / 2, float64(g.h) / 2, x, y, kx, ky, rot, 1}, warp{zoom: 1, sx: 1, sy: 1})
		return
	}
	s.c.part(g, place{float64(g.w) / 2, float64(g.h) / 2, x, y - 420*out, kx, ky, rot, 1}, warp{zoom: 1, sx: 1, sy: 1})
}

func (s *show) clouds(t, out float64) {
	in := ease((t - .1) / .8)
	for i, c := range [][4]float64{{180, 90, 1.5, 26}, {760, 160, 1.1, 40}, {1130, 80, 1.7, 22}, {420, 640, 1.2, 34}, {1010, 610, 1.4, 48}} {
		x := math.Mod(c[0]-c[3]*t*1.6+1600, 1600) - 160
		s.c.part(s.a.cloud, place{100, 50, x, c[1] + 5*math.Sin(t+float64(i)), c[2], c[2], 0, .3 * in * (1 - out)}, warp{zoom: 1, sx: 1, sy: 1})
	}
}

// beside is what stands next to Zuzu for the season. It goes away while something is wrong.
func (s *show) beside(t, out float64) {
	a := s.a
	if len(a.beside) == 0 || !roomy {
		return
	}
	al := 1.0
	if s.sc.sad || s.sc.name == "pray" {
		al = 1 - ease(t/.5) + out
		if al <= .01 {
			return
		}
	}
	live := ease(t/1.2) * (1 - out) // it stands still in the first and the last picture
	p := a.at[outfits[a.suit][2]]
	g := a.beside[0]
	x, y, W := 576+(p[0]+p[2])/2, 117+p[3], warp{zoom: 1, sx: 1, sy: 1}
	rot, hop := 0.0, 0.0
	switch a.suit {
	case "eid", "birthday", "newyear": // the balloons sway over their little present
		rot = .035 * live * sin(t*1.7)
	case "trip": // the suitcase cannot wait
		if u := math.Mod(t, 2.8) - 1.6; u > 0 && u < .9 && !s.calm {
			rot = .09 * live * sin(u/.9*4*math.Pi) * (1 - u/.9)
			hop = 9 * live * math.Abs(sin(u/.45*math.Pi))
		}
	case "adha": // the sheep hops now and then
		if u := math.Mod(t, 3.2) - 2.2; u > 0 && u < .8 && !s.calm {
			hop = 16 * live * math.Abs(sin(u/.4*math.Pi))
		}
	}
	at := place{float64(g.w) / 2, float64(g.h), x, y - hop, finer, finer, rot, math.Min(1, al)}
	s.c.part(g, at, W)
	if len(a.cake) > 0 { // the candles flicker
		p, g := a.at["cake1"], a.cake[0]
		if live > .5 && int(t*7)%2 == 1 {
			g = a.cake[1]
		}
		s.c.part(g, place{float64(g.w) / 2, float64(g.h), 576 + (p[0]+p[2])/2, 117 + p[3], finer, finer, 0, math.Min(1, al)}, W)
	}
	if len(a.beside) > 1 { // the light in the lantern breathes
		if at.alpha *= live * (.5 + .5*sin(t*2.6)); at.alpha > .02 {
			s.c.part(a.beside[1], at, W)
		}
	}
}

// umbrella goes where the right hand goes. It is put away for the prayer and when something is wrong.
func (s *show) umbrella(t, out float64, w warp) {
	a := s.a
	if a.held == nil {
		return
	}
	al := 1.0
	if s.sc.sad || s.sc.quiet {
		al = math.Min(1, 1-ease(t/.5)+out)
	}
	const hx, hy = 552, 518 // the hand, with the arm at rest
	box, p := a.at["umbrella"], a.Parts["arm1"].Pivot
	d := a.Rest["r"] - s.r.x
	sn, cs := math.Sin(d), math.Cos(d)
	x, y := p[0]+(hx-p[0])*cs-(hy-p[1])*sn, p[1]+(hx-p[0])*sn+(hy-p[1])*cs
	rot := .1*d + .035*ease(t/1.2)*(1-out)*sin(t*2.3)
	s.c.part(a.held, place{hx - box[0], hy - box[1], x - a.Floor[0], y - a.Floor[1], 1, 1, rot, al}, w)
}
