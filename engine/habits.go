// What makes each pet itself: tails, ears and an antenna that follow every movement, and small habits when nothing happens.
package main

import "math"

// limb is how far each piece is turned. Ears count outwards, a tail downwards.
type limb struct{ ear0, ear1, tail, tip, top, leaf, lamp float64 }

// habit is one small thing a pet does by itself: p is the pose, u the seconds since it began, e how much of it there is.
type habit struct {
	long float64
	act  func(s *show, p *pose, m *limb, u, e float64)
}

var (
	who    = "fluffy"
	want   limb // what the scene asks of the pieces, for one step
	pieces struct{ ear0, ear1, tail, tip, top, leaf, lamp spring }
	turn   = struct {
		at, last, seen float64
		kind, before   int
		own, mine      int  // the last one of its habits, and of the ways it has for the home
		felt           bool // the last one was for the home
		soon           bool // a pet that has just come shows itself early
	}{at: 4, kind: -1}
	before struct{ y, v float64 }
	twitch struct {
		at   float64
		side int
	}
	noteS *sprite
	beatN int
)

func wave(u, speed float64) float64 { return math.Sin(u * speed) }

// jumpy is a row of hops: how high, how long each, and the squash that goes with it.
func jumpy(p *pose, u, high, long, e float64) {
	f := frac(u / long)
	p.y += 4 * high * f * (1 - f) * e
	p.q += (.05*math.Abs(1-2*f) - .03) * e
}

var habits = map[string][]habit{
	"fluffy": {
		{5, func(s *show, p *pose, m *limb, u, e float64) { // music in its headphones
			jumpy(p, u, 13, .5, e)
			p.rz += .075 * wave(u, 2*math.Pi) * e
			p.l += (.5 + .35*wave(u, 2*math.Pi)) * e
			p.r += (.5 - .35*wave(u, 2*math.Pi)) * e
			s.calm = u > .5 && u < 4.4
			if n := int(u / .62); n != beatN && u > .4 && u < 4.2 {
				beatN = n
				side := float64(n%2*2 - 1)
				s.bits = append(s.bits, bit{x: s.in[0] + side*170, y: s.in[1] - 330, vx: side * 34, vy: -62, vp: 3, w: .62, s: noteS, life: 1.9, front: true})
			}
		}},
		{2.6, func(s *show, p *pose, m *limb, u, e float64) { // waves at you
			p.r += (1.75 + .3*wave(u, 13)) * e
			p.rz += .05 * e
			s.glad = u > .5 && u < 2
		}},
		{1.4, func(s *show, p *pose, m *limb, u, e float64) { // two happy bounces
			jumpy(p, u, 30, .5, e)
			s.glad = u < 1.2
		}},
	},
	"cat": {
		{3.8, func(s *show, p *pose, m *limb, u, e float64) { // watches its own tail
			m.tail += .3 * wave(u, 3.6) * e
			m.tip += .55 * wave(u-.25, 3.6) * e
			p.ex, p.ey, p.yaw = .95*e, .25*e, .55*e
			m.ear1 -= .14 * e
		}},
		{4.4, func(s *show, p *pose, m *limb, u, e float64) { // a fly! and a paw that wants it
			p.ex, p.ey = wave(u, 2.3)*e, (-.55+.4*wave(u, 3.7))*e
			p.yaw = .4 * p.ex
			m.ear0, m.ear1 = m.ear0-.16*e, m.ear1-.16*e
			m.tip += .4 * wave(u, 7) * e
			if u > 3 && u < 3.7 {
				k := math.Sin((u - 3) / .7 * math.Pi)
				p.r += 2.4 * k
				p.y += 22 * k
				s.wide = k
			}
		}},
		{3.8, func(s *show, p *pose, m *limb, u, e float64) { // a long stretch and a yawn
			k := math.Sin(math.Min(1, u/3.8) * math.Pi)
			p.q += .07 * wave(u/3.8*2*math.Pi, 1) * -1
			p.l, p.r = p.l+.9*k, p.r+.9*k
			s.yawn, s.sleepy = .85*ease((u-1)/.4)*(1-ease((u-2.5)/.4)), .75*k
			m.ear0, m.ear1 = m.ear0+.22*k, m.ear1+.22*k
			m.tail, m.tip = m.tail-.3*k, m.tip-.3*k
		}},
	},
	"puppy": {
		{3, func(s *show, p *pose, m *limb, u, e float64) { // so happy that all of it wags
			m.tail += .42 * wave(u, 21) * e
			p.rz += .022 * wave(u, 21) * e
			p.x += 5 * wave(u, 21) * e
			jumpy(p, u, 12, .42, e)
			s.glad = u > .3 && u < 2.6
		}},
		{3.6, func(s *show, p *pose, m *limb, u, e float64) { // "what did you say?"
			k := 1.0
			if u > 1.8 {
				k = -1
			}
			p.rz += .17 * k * e
			p.ey = -.2 * e
			m.ear0, m.ear1 = m.ear0+.3*math.Max(0, k)*e, m.ear1+.3*math.Max(0, -k)*e
			s.wide = .3 * e
		}},
		{1.7, func(s *show, p *pose, m *limb, u, e float64) { // shakes itself dry
			p.rz += .06 * wave(u, 27) * e
			p.x += 7 * wave(u, 27) * e
			m.ear0, m.ear1 = m.ear0+(.45+.3*wave(u, 27))*e, m.ear1+(.45-.3*wave(u, 27))*e
			m.tail += .3 * wave(u, 27) * e
			s.calm = u > .15 && u < 1.4
		}},
	},
}

// alone lets the pet at home do one of its own things now and then, and says whether it is doing one.
func alone(s *show, p *pose, t float64) bool {
	list := ways()
	if turn.kind >= len(list) && turn.kind != passing { // the weather has changed meanwhile
		turn.kind = -1
	}
	if t < turn.last || t-turn.last > 5 { // home again
		turn.at, turn.kind = t+3+3*s.rnd.Float64(), -1
		if turn.soon {
			turn.at, turn.soon = t+.9, false
		}
	}
	turn.last = t
	if t < turn.at || len(list) == 0 {
		return false
	}
	if turn.kind < 0 {
		beatN = -1
		first := len(list) - len(moody())
		if first < len(list) && !turn.felt { // every second turn, and not always the same
			turn.mine++
			turn.kind = first + turn.mine%(len(list)-first)
		} else {
			turn.kind = (turn.own + 1 + s.rnd.Intn(max(1, first-1))) % first
			turn.own = turn.kind
		}
		turn.felt, turn.before = turn.kind >= first, turn.kind
	}
	h := once
	if turn.kind != passing {
		h = list[turn.kind]
	}
	u := t - turn.at
	if u > h.long {
		turn.at, turn.kind = t+5+6*s.rnd.Float64(), -1
		if mood == "night" { // longer rests
			turn.at += 5
		}
		return false
	}
	h.act(s, p, &want, u, ease(u/.35)*(1-ease((u-h.long+.4)/.4)))
	if folk[who] && turn.kind == len(list)-len(moody()) { // its own way with a song, and with a late hour
		switch mood {
		case "music":
			notes(s, u, h.long)
		case "night":
			sleeping(s, u, 1.6, h.long)
		}
	}
	return true
}

// follow moves the pieces: by themselves a little, with the feelings, and late behind every hop and turn.
func follow(s *show, calm bool, dt float64) {
	m, t := want, s.t
	unmoved = calm
	haunt(s, calm, dt)
	want = limb{}
	asked, holds = holds, wishes{}
	v := 0.0
	if dt > 0 {
		v = math.Max(-900, math.Min(900, (s.y-before.y)/dt))
	}
	before.y = s.y
	before.v += (v - before.v) * math.Min(1, dt*30)
	on := t < s.sc.leave
	if calm {
		m = limb{}
	} else {
		late, turning := before.v*.0007, s.rz.v
		sad := s.sc.sad && on
		switch who {
		case "cat":
			m.tail += .06 * math.Sin(t*1.1)
			m.tip += .2 * math.Sin(t*1.1-.9)
			if sad {
				m.ear0, m.ear1, m.tail = m.ear0+.4, m.ear1+.4, m.tail+.16
			} else if s.glad {
				m.tail, m.tip = m.tail-.22, m.tip+.3*math.Sin(t*8)
			}
		case "puppy":
			m.tail += .08 * math.Sin(t*5)
			if sad {
				m.tail += .4
				m.ear0, m.ear1 = m.ear0-.06, m.ear1-.06
			} else if s.glad || s.sc.name != "idle" && on {
				m.tail += .3 * math.Sin(t*20)
			}
			late *= -1.6 // they hang
		case astronaut, mira, radio, detective, stones, armour, cactus, espresso:
			late = 0
		}
		if s.wide > 0 && !sad {
			m.ear0, m.ear1 = m.ear0-.1*s.wide, m.ear1-.1*s.wide
		}
		if t > twitch.at || t < twitch.at-9 { // an ear that hears something
			twitch.at, twitch.side = t+2.5+5*s.rnd.Float64(), s.rnd.Intn(2)
		}
		if d := twitch.at - t; d < .12 && !sad && who != "panda" && who != "puppy" && who != "crane" {
			if twitch.side == 0 {
				m.ear0 += .3
			} else {
				m.ear1 += .3
			}
		}
		m.ear0 += late - turning*.05
		m.ear1 += late + turning*.05
		if who == "puppy" {
			late = -late
		}
		m.tail += late + turning*.05
		m.tip += late + turning*.06
		m.top -= turning*.12 + s.x.v*.0006
		if grownups[who] == nil && !folk[who] {
			m.leaf += late*1.5 - turning*.12
		} else {
			m.leaf -= turning * .05
		}
	}
	hold := func(v, most float64) float64 { return math.Max(-most, math.Min(most, v)) }
	l := &pieces
	l.ear0.to(hold(m.ear0, 1), 420, 19, dt)
	l.ear1.to(hold(m.ear1, 1), 420, 19, dt)
	l.tail.to(hold(m.tail, .5), 420, 19, dt)
	l.tip.to(hold(m.tip, .7), 300, 15, dt)
	l.top.to(hold(m.top, .6), 500, 9, dt)
	l.leaf.to(hold(m.leaf, .8), 300, 10, dt)
	l.lamp.to(math.Max(0, math.Min(1, m.lamp)), 400, 36, dt)
}

// limbs draws the pieces: most of them behind the body, so that the fur covers where they begin.
func (s *show) limbs(front bool, w warp) {
	if who == shadow {
		s.mane(front, w)
		return
	}
	a, l := s.a, &pieces
	one := func(n string, rot, dx, dy, alpha float64) {
		p, ok := a.Parts[n]
		if !ok {
			return
		}
		px, py, k := p.Pivot[0], p.Pivot[1], 1/a.K
		s.c.part(a.pic[n], place{px*a.K - p.X, py*a.K - p.Y, px - a.Floor[0] + dx, py - a.Floor[1] + dy, k, k, rot, alpha}, w)
	}
	// where a point of one piece goes when that piece turns
	moved := func(n, on string, rot float64) (float64, float64) {
		p, b := a.Parts[n], a.Parts[on]
		if len(p.Pivot) == 0 || p.W == 0 || b.W == 0 {
			return 0, 0
		}
		x, y := p.Pivot[0]-b.Pivot[0], p.Pivot[1]-b.Pivot[1]
		return x*math.Cos(rot) - y*math.Sin(rot) - x, x*math.Sin(rot) + y*math.Cos(rot) - y
	}
	if front == (who == "puppy") { // its ears hang in front
		out := 1.0
		if who == "puppy" { // hanging: outwards is the other way round
			out = -1
		}
		one("ear0", -l.ear0.x*out, 0, 0, 1)
		one("ear1", l.ear1.x*out, 0, 0, 1)
	}
	if front {
		one("leaf", l.leaf.x, 0, 0, 1)
		x, y := moved("lamp", "top", l.top.x)
		one("lamp", 0, x, y, l.lamp.x)
		return
	}
	x, y := moved("tip", "tail", l.tail.x)
	one("tip", l.tail.x+l.tip.x, x, y, 1)
	one("tail", l.tail.x, 0, 0, 1)
	if who == "lantern" && a.cap != nil { // the ring would stick out of the hat
		return
	}
	one("top", l.top.x, 0, 0, 1)
}

// note is two notes tied together, with soft edges.
func note() *sprite {
	const w, h, fine = 72, 80, 5
	s := &sprite{w, h, make([]uint32, w*h)}
	in := func(x, y float64) bool {
		for _, c := range [2]float64{17, 53} {
			u, v := x-c, y-64
			if u, v = u*.92-v*.39, u*.39+v*.92; u*u/150+v*v/85 < 1 {
				return true
			}
		}
		if (x > 24 && x < 30 || x > 60 && x < 66) && y > 18-(x-24)*.2 && y < 64 {
			return true
		}
		top := 14 - (x-24)*.2
		return x > 24 && x < 66 && y > top && y < top+13
	}
	for y := 1; y < h-1; y++ {
		for x := 1; x < w-1; x++ {
			n := 0
			for i := 0; i < fine*fine; i++ {
				if in(float64(x)+(float64(i%fine)+.5)/fine, float64(y)+(float64(i/fine)+.5)/fine) {
					n++
				}
			}
			s.pix[y*w+x] = scale(0xfffff0d8, uint32(n*255/(fine*fine)))
		}
	}
	return s
}
