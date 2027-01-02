// The astronaut: a grown-up that is no animal. Two lights behind a dark visor are its whole face, its arms have an elbow,
// and it never hops about. What the others do with a jump, it does with a look, a nod and one hand.
package main

import "math"

const astronaut = "astronaut"

var (
	steady struct { // the arms without the fast waving of the others
		l, r, t float64
		own     bool // this movement was made for it
	}
	gaze    struct{ t, worry float64 }
	onRight bool // the words are on its right side, as in Arabic
)

// towards does something that has to do with the words, or with what is beside it: in Arabic it is the other way round.
func towards(p *pose, f func()) {
	if !onRight {
		f()
		return
	}
	b, w, h := *p, want, holds
	holds.hand, holds.sway = [2]string{}, [2]float64{}
	f()
	for i := range h.hand {
		if n := holds.hand[1-i]; n != "" {
			h.hand[i], h.sway[i] = n, holds.sway[1-i]
		}
	}
	h.cup, h.sip = holds.cup, holds.sip
	holds = h
	p.l, p.r = b.l+p.r-b.r, b.r+p.l-b.l
	p.x, p.rz, p.ex, p.yaw = 2*b.x-p.x, 2*b.rz-p.rz, 2*b.ex-p.ex, 2*b.yaw-p.yaw
	want.tail, want.tip = w.tail+want.tip-w.tip, w.tip+want.tail-w.tail
	want.leaf = 2*w.leaf - want.leaf
}

// shoulder and elbow say how far an arm is turned for a hand that is so high. extra bends the elbow more, or across the chest.
func reach(v, extra float64) (shoulder, elbow float64) {
	u := v - .4
	shoulder = math.Max(-.12, math.Min(1.5, .62*u))
	elbow = math.Max(0, math.Min(1.45, .78*(u-.2)))
	return shoulder, math.Max(-2.3, math.Min(2.2, elbow+extra))
}

func (s *show) elbows() [2]float64 { return [2]float64{pieces.tail.x * 4, pieces.tip.x * 4} }

// joints are where the elbow and the hand of one side are, from the floor point of the picture.
func (s *show) joints(i int) (sh, el float64, ex, ey, hx, hy float64) {
	a, n := s.a, [2][2]string{{"arm0", "fore0"}, {"arm1", "fore1"}}[i]
	v := s.l.x
	if i == 1 {
		v = s.r.x
	}
	sh, el = reach(v, s.elbows()[i])
	if who == radio { // a hand that has nothing to do is on its hip
		k := (1 - ease((v-.45)/.45)) * (1 - ease(math.Abs(s.elbows()[i])/.5)) * hips
		sh, el = sh+(.62-sh)*k, el+(-1.25-el)*k
	}
	d := float64(1 - 2*i)
	sh, el = sh*d, el*d
	A, E := a.Parts[n[0]].Pivot, a.Parts[n[1]].Pivot
	x, y := E[0]-A[0], E[1]-A[1]
	ex = A[0] + x*math.Cos(sh) - y*math.Sin(sh)
	ey = A[1] + x*math.Sin(sh) + y*math.Cos(sh)
	l, r := 74.0, sh+el+.16*d
	if who != astronaut {
		l, r = 92, sh+el
	}
	return sh, el, ex, ey, ex - l*math.Sin(r), ey + l*math.Cos(r)
}

func (s *show) human(t, out float64, w warp) bool {
	a, c, l, k := s.a, s.c, &pieces, 1/s.a.K
	at := func(n string, x, y, sx, sy, rot, alpha float64) {
		if p, ok := a.Parts[n]; ok && a.pic[n] != nil {
			c.part(a.pic[n], place{p.Pivot[0]*a.K - p.X, p.Pivot[1]*a.K - p.Y, x - a.Floor[0], y - a.Floor[1], k * sx, k * sy, rot, alpha}, w)
		}
	}
	on := t < s.sc.leave
	arm := func(i int) {
		n := [2][2]string{{"arm0", "fore0"}, {"arm1", "fore1"}}[i]
		sh, el, ex, ey, _, _ := s.joints(i)
		q := a.Parts[n[0]].Pivot
		if who == radio { // the arms are on the cabinet, and go with it
			ex, ey = ex+carry.x, ey+carry.y
			at(n[1], ex, ey, 1, 1, sh+el, 1)
			at(n[0], q[0]+carry.x, q[1]+carry.y, 1, 1, sh, 1)
			return
		}
		at(n[1], ex, ey, 1, 1, sh+el, 1)
		at(n[0], q[0], q[1], 1, 1, sh, 1)
	}
	p := a.Parts["body"]
	c.part(a.pic["body"], place{0, 0, p.X*k - a.Floor[0], p.Y*k - a.Floor[1], k, k, 0, 1}, w)
	if g, ok := a.Parts["glow"]; ok && who != radio { // the light on its chest goes with its voice
		v := math.Min(1, .22+.1*math.Sin(t*1.7)+.9*s.g.x+l.lamp.x) * math.Max(.15, math.Min(1, s.eye.x))
		at("glow", g.Pivot[0], g.Pivot[1], 1, 1, 0, v)
	}
	yaw, bow := math.Max(-1.2, math.Min(1.2, s.yaw.x)), s.bow.x
	H := a.Parts["cheeks"].Pivot
	lean := l.leaf.x + yaw*.05
	hx, hy := H[0]+yaw*9, H[1]+s.ey.x*3.5+bow*38
	gx, gy, tx, ty := 17.0, 11.0, 6.0, 14.0
	if who == radio { // it sits on its legs, and taps along with them
		lean = l.leaf.x*.55 + yaw*.03
		hx, hy = H[0]+yaw*3, H[1]-2-1.6*s.g.x
		x, y := a.Parts["arm0"].Pivot[0]-H[0], a.Parts["arm0"].Pivot[1]-H[1]
		carry.x, carry.y = hx-H[0]+x*math.Cos(lean)-y*math.Sin(lean)-x, hy-H[1]+y*math.Cos(lean)-y
		gx, gy, tx, ty = 7, 6, 5, 9
		arm(1)
	} else {
		arm(0)
		arm(1)
	}
	// the helmet turns on its collar
	at("cheeks", hx, hy, 1, 1, lean, 1)
	if g := a.Parts["glow"]; who == radio { // the dial is lit, and gets brighter with every word
		dx, dy := g.Pivot[0]-H[0], g.Pivot[1]-H[1]
		at("glow", hx+dx*math.Cos(lean)-dy*math.Sin(lean), hy+dx*math.Sin(lean)+dy*math.Cos(lean), 1, 1, lean, math.Min(1, .06+.05*math.Sin(t*1.7)+.85*s.g.x+.6*l.lamp.x)*math.Max(.15, math.Min(1, s.eye.x)))
		arm(0)
	}

	// the lights
	sad := s.sc.sad && on
	worry := 0.0
	if sad || s.brow > 0 && on {
		worry = 1
	}
	if d := t - gaze.t; d < 0 || d > .3 {
		gaze.worry = worry
	} else {
		gaze.worry += (worry - gaze.worry) * (1 - math.Exp(-d*9))
	}
	gaze.t = t
	closed := 1 - math.Min(1, s.eye.x)
	if u := math.Abs(t-s.blink-.08) / .08; u < 1 {
		closed = math.Max(closed, 1-math.Max(.08, u))
	}
	shut, glad := s.calm && on, s.glad || t-s.poke < .9
	red := on && (s.sc.name == "smoke" || s.sc.name == "leak" || s.sc.name == "intruder")
	for i, e := range [2]string{"0", "1"} {
		side := float64(i*2 - 1)
		off := closed
		if i == s.wink-1 {
			off = 1
		}
		n, sy, rot, al := "eye"+e, math.Max(.16, 1-off), -side*.24*gaze.worry, 1.0
		switch {
		case shut || off > .8:
			n, sy, rot, al = "shut"+e, 1, 0, .85
		case glad && !red:
			n, sy, rot = "glad"+e, 1, 0
		case red:
			n, al = "alarm"+e, .86+.14*math.Sin(t*6)
			rot *= .3
		case sad || s.wide > 0:
			n = "wide" + e
			if who == radio {
				rot *= .8
			}
		}
		sy *= 1 + .1*s.g.x
		q := a.Parts[n].Pivot
		if len(q) < 2 {
			continue
		}
		dx, dy := q[0]-H[0]+yaw*gx+s.ex.x*gy, q[1]-H[1]+s.ey.x*tx+bow*ty
		x, y := dx*math.Cos(lean)-dy*math.Sin(lean), dx*math.Sin(lean)+dy*math.Cos(lean)
		at(n, hx+x, hy+y, 1-.12*math.Max(0, yaw*side), sy, lean+rot, al)
	}
	s.hat(t, out, w, hx, hy, H, lean)
	return true
}

// perform plays a scene: the astronaut has its own way in the ones that matter, and a calm version of all the others.
func (s *show) perform(p *pose, t, b float64) {
	steady.own = false
	if !folk[who] {
		s.sc.act(s, p, t, b)
		return
	}
	f := calmly[s.sc.name]
	if g := theirs[who][s.sc.name]; g != nil {
		f = g
	}
	if f != nil {
		steady.own = true
		f(s, p, t)
		s.around(t)
		return
	}
	rest := *p
	s.sc.act(s, p, t, b)
	if who == mira && s.sc.name == "idle" && p.l < .9 && holds.cup == 0 { // at rest she has her mug
		holds.cup = 1
	}
	if !steady.own {
		p.y *= .25
		p.x *= .5
		p.rz = rest.rz + (p.rz-rest.rz)*.45
		p.q = rest.q + (p.q-rest.q)*.25
		p.spin *= 0
	}
}

// around is what the grown-ups have in the air around them, the same as everybody else: they stand still, the scene does not.
func (s *show) around(t float64) {
	next := func(from, step, rest float64) bool { // one more of them
		n := int((t - from) / step)
		if t < from || n < s.burst || t > s.sc.leave-rest {
			return false
		}
		s.burst = n + 1
		return true
	}
	at := func(n int, from float64) bool { // once
		if s.burst != n || t < from {
			return false
		}
		s.burst++
		return true
	}
	switch s.sc.name {
	case "smoke": // at the flame, on the Echo Show. Other screens have more power, and get smoky
		if next(.35, .42, 1.6) {
			s.bits = append(s.bits, bit{x: 180 + (s.rnd.Float64()-.5)*90, y: 130, vx: (s.rnd.Float64() - .5) * 40, vy: -45, vp: 1, w: .5 + .4*s.rnd.Float64(), s: s.a.cloud, g: -20, life: 1.8})
		}
	case "leak":
		if next(.35, .11, 1.2) {
			s.bits = append(s.bits, bit{x: 40 + s.rnd.Float64()*(W-80), y: -30, vy: 160, w: .3 + .4*s.rnd.Float64(), s: s.a.drop, g: 900, life: 1.35, front: s.rnd.Intn(2) == 0})
		}
	case "warm":
		if next(.8, 1.15, 1.2) {
			d := float64(s.burst%2*2 - 1)
			s.bits = append(s.bits, bit{x: s.in[0] + d*105, y: s.in[1] - 330, vx: d * 40, vy: -90, w: .5, s: s.a.drop, g: 300, life: 1.2, front: true})
		}
	case "battery":
		s.snore(t, 3.8, 1.1)
	case "night":
		s.snore(t, 3, .9)
	case "washer":
		if at(0, 1) {
			s.float(s.a.star, 10, s.in[0], s.in[1]-310, .5)
		}
	case "welcome", "fine":
		if at(0, .6) {
			s.float(s.a.star, 9, s.in[0], s.in[1]-310, .5)
		}
		if at(1, 2.7) {
			s.float(s.a.heart, 9, s.in[0], s.in[1]-390, .58)
		}
	case "thanks":
		if at(0, 1) {
			s.float(s.a.heart, 8, s.in[0], s.in[1]-390, .55)
			s.float(s.a.star, 8, s.in[0], s.in[1]-310, .5)
		}
	}
}

// smoky is the smoke that rises behind everybody while there is a smoke alarm.
func (s *show) smoky(t, out float64) {
	if s.sc.name != "smoke" {
		return
	}
	const all = 12
	in, wide := ease((t-.4)/1.2)*(1-out), 70.0
	if !folk[who] { // the others are round
		wide = 150
	}
	for i := range all {
		n := float64(i)
		u := t/3.4 + n/all + .5
		u -= math.Floor(u)
		d := float64(i%2*2 - 1)
		x := s.in[0] + d*(wide+95*math.Abs(math.Sin(n*2.4))*(.6+.6*u)) + 22*math.Sin(t*1.3+n*1.7)
		y, k, al := s.in[1]-10-470*u, .45+1.15*u, math.Min(1, 8*u)*math.Pow(1-u, .5)*in
		for _, c := range [3][3]float64{{0, 0, 1}, {-52, 26, .8}, {46, 34, .72}} { // three balls make a cloud
			s.c.part(s.a.shade, place{100, 20, x + c[0]*k*d, y + c[1]*k, k * c[2], k * c[2] * 4.8, 0, al}, warp{zoom: 1, sx: 1, sy: 1})
		}
	}
}

// settled takes the fast shaking out of its arms.
func settled(t float64, l, r, q *float64) {
	if !folk[who] {
		return
	}
	d := t - steady.t
	steady.t = t
	if d < 0 || d > .3 {
		steady.l, steady.r = *l, *r
		return
	}
	f := 1 - math.Exp(-d*7)
	steady.l += (math.Min(2.35, *l) - steady.l) * f
	steady.r += (math.Min(2.35, *r) - steady.r) * f
	*l, *r = steady.l, steady.r
	*q = 1 + (*q-1)*.5
}

// drift is how it hangs in the air, without weight. e is how much of it there is.
func drift(p *pose, u, e float64) {
	p.y += (20 + 7*math.Sin(u*1.25)) * e
	p.x += 9 * math.Sin(u*.8) * e
	p.rz += .05 * math.Sin(u*.9) * e
}

// tells has it speak: it looks at you, then at the words, one open hand towards them.
func tells(s *show, p *pose, t, from float64) {
	towards(p, func() { says(s, p, t, from) })
}

func says(s *show, p *pose, t, from float64) {
	e, v := ease((t-from)/.6), s.g.x
	p.l += (1.25 + .12*math.Sin(t*1.6) + .2*v) * e
	want.tail += .1 * e
	p.r += (.12 + .06*math.Sin(t*1.3)) * e
	k := .5 + .5*math.Tanh(6*math.Sin(t*1.05)) // now you, now the words
	p.ex, p.yaw = -.8*k*e, -.5*k*e
	p.ey += .25 * v
	want.leaf += .03 * math.Sin(t*1.4) * e
	if u := math.Mod(math.Max(0, t-from), 7.5); t > from && u < 4.6 { // her hand rests now and then
		hold(0, "give", .05*math.Sin(t*1.6)+.06*v)
	}
}

var calmly map[string]func(s *show, p *pose, t float64)

func init() {
	nods := func(p *pose, u float64) { p.ey += .9 * math.Sin(math.Min(1, math.Max(0, u/.7))*math.Pi) }
	checks := func(p *pose, e float64) { // looks at the display on its arm
		if who == radio { // it has none: its eyes go to its own scale
			p.ex, p.ey, p.yaw = p.ex+.5*e, p.ey+.8*e, p.yaw+.3*e
			want.lamp += .4 * e
			return
		}
		if e > .3 {
			hold(1, "watch", 0)
		}
		p.r += .55 * e
		want.tip -= .5 * e
		p.ex, p.ey, p.yaw = p.ex+.45*e, p.ey+.9*e, p.yaw+.25*e
		want.leaf += .06 * e
	}
	greet := func(s *show, p *pose, t float64) { // one hand up, and a nod
		e := bump(t, .15, 3.1, .5)
		p.r += 1.2 * e
		want.tip += .35*e + .07*math.Sin(t*5.5)*bump(t, .7, 2.7, .3)
		if t > .15 && t < 2.9 {
			hold(1, "palm", .2*math.Sin(t*7)*bump(t, .6, 2.7, .3))
		}
		want.leaf += .05 * e
		s.glad = t > .8 && t < 3
		nods(p, t-3)
		if t > 3.4 {
			tells(s, p, t, 3.4)
		}
	}
	calmly = map[string]func(s *show, p *pose, t float64){
		"door": func(s *show, p *pose, t float64) { // turns its head to the door, then tells you
			a := bump(t, .05, 1.5, .3)
			towards(p, func() {
				p.yaw, p.ex = -1.1*a, -1*a
				p.rz -= .03 * a
				want.leaf -= .05 * a
			})
			s.brow = ease((t - .5) / .3)
			tells(s, p, t, 1.5)
		},
		"smoke": func(s *show, p *pose, t float64) { // no panic: one hand up, and the way out
			s.brow, s.wide = 1, 1
			a := ease(t / .3)
			p.q = 1 + .012*a
			towards(p, func() {
				p.r += 1.25 * a
				want.tip += .36 * a
				hold(1, "palm", .03*math.Sin(t*3))
				if t > 1.3 { // over there, now
					k := math.Max(0, math.Sin((t-1.3)*3.4))
					p.l += (1.1 + .2*k) * ease((t-1.3)/.3)
					want.tail += .08 * k
					hold(0, "give", .16*k)
				}
			})
			p.yaw = .35 * math.Sin(t*2.6)
			p.ey += .2 * s.g.x
			want.lamp += .5 + .5*math.Sin(t*9)
		},
		"leak": func(s *show, p *pose, t float64) { // sees the floor, lifts a hand, and tells you
			s.brow, s.wide = 1, .8
			a := bump(t, .05, 1.9, .3)
			p.ey, p.ex, p.yaw = 1*a, -.4*a, -.3*a
			p.y = 8 * bump(t, .5, 1.2, .2)
			p.l, p.r = p.l+.6*a, p.r+.6*a
			if t < 1.8 {
				hold(1, "palm", 0)
			}
			want.lamp += .5 + .5*math.Sin(t*6)
			tells(s, p, t, 1.9)
		},
		"battery": func(s *show, p *pose, t float64) { // its own lights get weak too
			e := ease(t / 1.1)
			s.sleepy = (.34 + .1*math.Sin(t*2.2)) * e
			p.ey += .5 * e * (1 - .6*ease((t-2)/.5))
			p.q -= .012 * e
			want.leaf += .07 * e
			tells(s, p, t, 2)
		},
		"washer": func(s *show, p *pose, t float64) { // reads it from its arm, and gives a hand sign
			checks(p, bump(t, .1, 1.7, .35))
			k := bump(t, 1.8, 3.6, .35)
			if who != mira { // she goes straight on from her watch to the words
				p.r += 1.0 * k
				want.tip += .34 * k
			}
			s.glad = t > 1.7 && t < 3.5
			nods(p, t-1.9)
			if t > 3.4 {
				tells(s, p, t, 3.4)
			}
		},
		"night": func(s *show, p *pose, t float64) { // sleeps without weight
			e := ease(t / 1.6)
			s.sleepy = .3*ease(t/1.2) + .7*ease((t-1.7)/.9)
			drift(p, t, e)
			p.l, p.r = p.l+.32*e, p.r+.32*e
			want.tail, want.tip = want.tail-.12*e, want.tip-.1*e
			p.ey += .5 * e
			want.leaf += (.1 + .02*math.Sin(t*.8)) * e
		},
		"intruder": func(s *show, p *pose, t float64) { // stands its ground: an open hand that says stop, and it keeps watching
			s.brow, s.wide = .7, .6
			a := ease(t / .35)
			p.q = 1 + .016*a
			k := math.Max(-1, math.Min(1, 2*math.Sin(t*1.7)))
			towards(p, func() {
				p.l += (1.35 + .08*math.Sin(t*2.1)) * a
				want.tail += .3 * a
				p.r += .2 * a
				hold(0, "palm", .03*math.Sin(t*2.1))
			})
			p.yaw, p.ex = .55*k*a, .6*k*a
			p.ey += .2 * s.g.x
			want.lamp += .5 + .5*math.Sin(t*9)
		},
		"warm": func(s *show, p *pose, t float64) { // reads the number from its arm, and tells you
			checks(p, bump(t, .1, 1.9, .35))
			s.brow = ease((t - 1.5) / .4)
			tells(s, p, t, 1.9)
		},
		"air": func(s *show, p *pose, t float64) { // a slow breath, then the window
			b := bump(t, .1, 1.9, .5)
			p.q += .018 * b
			p.ey -= .5 * b
			tells(s, p, t, 1.9)
		},
		"hello": greet, "welcome": greet, "thanks": greet, "fine": greet, "relief": greet,
	}
	habits[astronaut] = []habit{
		{6.4, func(s *show, p *pose, m *limb, u, e float64) { // for a moment it forgets the floor
			steady.own = true
			drift(p, u, ease((u-.2)/1.5)*(1-ease((u-4.7)/1.3)))
			p.l, p.r = p.l+.5*e, p.r+.42*e
			m.leaf += .05 * math.Sin(u*1.1) * e
		}},
		{4.6, func(s *show, p *pose, m *limb, u, e float64) { // reads the display on its arm
			checks(p, bump(u, .2, 3.3, .45))
			nods(p, u-3.4)
		}},
		{3.4, func(s *show, p *pose, m *limb, u, e float64) { // a hand for you
			k := bump(u, .1, 3.1, .5)
			p.r += 1.2 * k
			m.tip += .35*k + .07*math.Sin(u*5.5)*bump(u, .6, 2.6, .3)
			s.glad = u > .7 && u < 2.7
		}},
		{5.4, func(s *show, p *pose, m *limb, u, e float64) { // looks round the room, as on watch
			k := math.Max(-1, math.Min(1, 1.8*wave(u-.2, 2*math.Pi/5)))
			p.yaw, p.ex = .95*k*e, .8*k*e
			m.leaf += .04 * k * e
		}},
	}
	traits[astronaut] = trait{
		touch: func(s *show, p *pose, m *limb, u, e float64) { // leans its helmet towards your hand
			m.leaf += .1 * e
			s.glad = true
		},
		home: habit{3.6, func(s *show, p *pose, m *limb, u, e float64) {
			k := bump(u, .1, 2.6, .45)
			p.r += 1.1 * k
			m.tip += .35 * k
			s.glad = u > .6 && u < 2.5
			nods(p, u-2.5)
		}},
		music: habit{6, func(s *show, p *pose, m *limb, u, e float64) { // nods along, nothing more
			p.ey += .55 * (.5 + .5*wave(u, beatT)) * e
			m.leaf += .05 * wave(u, beatT/2) * e
			p.r += .2 * e
			m.lamp += .5 * (.5 + .5*wave(u, beatT)) * e
		}},
		night: habit{7, func(s *show, p *pose, m *limb, u, e float64) { // dozes in the air
			steady.own = true
			s.sleepy = ease((u-.6)/.9) * (1 - ease((u-5.6)/.6))
			drift(p, u, ease((u-.2)/1.6)*(1-ease((u-5.2)/1.4)))
			p.l, p.r = p.l+.35*e, p.r+.35*e
			p.ey += .5 * e
		}},
		worry: habit{4.8, func(s *show, p *pose, m *limb, u, e float64) { // stands watch
			k := math.Max(-1, math.Min(1, 2*wave(u, 2.6)))
			p.yaw, p.ex = .8*k*e, .9*k*e
			s.brow, s.wide = .8*e, .4*e
			p.r += .3 * e
		}},
	}
}
