package main

import "math"

// scene is one alert: its words when none are given, how long it stays, and what Zuzu does in it.
type scene struct {
	name, head    string
	split         bool    // given words go under the headline instead of in its place
	settle        float64 // the lively part is over
	leave, length float64
	sad           bool       // frowns, and stays in the feeling until the end
	mild          bool       // stays in it too, with a smile
	tint          [3]float64 // the colour of the room
	img           string     // the headline as a picture, for Arabic
	tap           bool       // an answer to a finger: quick, and the next tap brings the next one
	then          string     // goes straight into this one
	ask           string     // answers under the words: "Done|Later"
	stay          bool       // goes on for as long as the finger does
	sub           string     // small words under the headline
	look          float64    // looks around first, for this long
	quiet         bool       // leaves the speaker alone, and a tap ends it
	act           func(s *show, p *pose, t, b float64)
}

type pose struct{ x, q, rz, l, r, yaw, ex, ey, zoom, y, spin, bow float64 }

var scenes = map[string]*scene{
	// worried, alarmed, tired
	"door":    {name: "door", head: "Door still open!", split: true, sad: true, tint: [3]float64{1.25, .78, .5}, settle: 5.6, leave: 11.5, act: door},
	"battery": {name: "battery", head: "Low battery!", split: true, sad: true, tint: [3]float64{.62, .72, .92}, settle: 5.4, leave: 11.5, act: battery},
	"smoke":   {name: "smoke", head: "Smoke detected!", split: true, sad: true, tint: [3]float64{2.1, .4, .25}, settle: 6, leave: 12.5, act: smoke},
	"leak":    {name: "leak", head: "Water leak!", split: true, sad: true, tint: [3]float64{.28, .75, 1.75}, settle: 6, leave: 12.5, act: leak},
	// content, proud, curious, sleepy, calm
	"washer": {name: "washer", head: "Laundry is done!", split: true, settle: 4.2, leave: 9.5, act: washer},
	"dishes": {name: "dishes", head: "Dishes are ready!", split: true, settle: 4.2, leave: 9.5, act: dishes},
	"hello":  {name: "hello", head: "Hi there!", settle: 3, leave: 6, act: hello},
	"tickle": {name: "tickle", head: "Hehe, that tickles!", tap: true, settle: 3.5, leave: 4.6, act: tickle},
	"again":  {name: "again", head: "Again, again!", tap: true, settle: 3.7, leave: 4.8, act: again},
	"flip":   {name: "flip", head: "Wheee!", tap: true, settle: 1.9, leave: 3.7, act: flip},
}

func init() { // touch, moods and answers
	for _, s := range []*scene{
		{name: "purr", head: "Mmmm, that's nice!", stay: true, settle: 3.6, leave: 4.6, act: purr},
		{name: "hug", head: "I love hugs!", stay: true, settle: 3, leave: 3.8, act: hug},
		{name: "dizzy", head: "Whoa, so dizzy!", settle: 3.4, leave: 3.5, then: "grumpy", act: dizzy},
		{name: "grumpy", head: "Hmph! Too many pokes!", sad: true, settle: 3, leave: 3.1, then: "forgive", act: grumpy},
		{name: "forgive", head: "Okay, I forgive you!", settle: 2.8, leave: 3.7, act: forgive},
		{name: "wake", head: "Huh? It's so late...", mild: true, settle: 3.6, leave: 4.4, act: wake},
		{name: "uneasy", head: "I'm a little worried...", sad: true, settle: 3.4, leave: 4.6, act: uneasy},
		{name: "cold", head: "Brrr! It's cold outside!", mild: true, settle: 3.8, leave: 4.8, act: cold},
		{name: "hot", head: "Phew, it's so hot!", mild: true, settle: 3.6, leave: 4.6, act: hot},
		{name: "rain", head: "Rainy day!", settle: 4, leave: 5.2, act: rain},
		{name: "five", head: "High five!", settle: 2, leave: 2.9, act: five},
		{name: "okay", head: "Okie dokie!", settle: 1.5, leave: 2.3, act: okay},
	} {
		s.tap = true
		s.length = s.leave + 1.1
		scenes[s.name] = s
	}
	for _, s := range []*scene{
		{name: "thanks", head: "Thank you!", split: true, settle: 4, leave: 7, act: thanks},
		{name: "relief", head: "All good now!", split: true, settle: 4, leave: 7, act: relief},
	} {
		s.length = s.leave + 1.1
		scenes[s.name] = s
	}
}

func init() {
	for _, s := range scenes {
		s.length = s.leave + 1.1
	}
}

func sin(x float64) float64 { return math.Sin(x) }

// hop is one jump of a beat's part p: height off the floor and how the body stretches.
func hop(h, p float64) (y, q float64) {
	const down = .2
	if p < 0 || p > 1 {
		return 0, 1
	}
	if p < down {
		return 0, .88
	}
	u := (p - down) / (1 - down)
	return 4 * h * u * (1 - u), 1 + .09*math.Abs(1-2*u)
}

func frac(b float64) float64 { return b - math.Floor(b) }

// chat moves Zuzu along with its voice: small nods, and hands that talk.
func (s *show) chat(p *pose, t float64) {
	v := s.g.x
	p.q += .05 * v
	p.rz += .05 * sin(t*3.1)
	p.yaw += .22 * sin(t*1.9)
	p.l = .7 + .5*v + .25*sin(t*4.3)
	p.r = .7 + .5*v + .25*sin(t*3.7+2)
}

// point has the hand on the words' side show them.
func (s *show) point(p *pose, t float64) {
	p.l = 1.75 + .12*sin(t*5)
	p.yaw = -.55
	p.rz -= .07
	p.ex, p.ey = -.8, -.15
}

// worry keeps Zuzu uneasy: hands together, small steps, eyes back to the thing.
func (s *show) worry(p *pose, t float64) {
	p.l, p.r = 1.05+.14*sin(t*7), 1.05+.14*sin(t*7+.6)
	p.x = 16 * sin(t*2.6)
	p.rz = .05 * sin(t*2.6+.8)
	p.q += .012 * sin(t*9)
	if sin(t*1.3) > .1 {
		p.ex, p.ey, p.yaw = -.9, -.4, -.5
	}
}

func door(s *show, p *pose, t, b float64) {
	s.brow = 1
	switch {
	case t < 1.2: // hears the bell, leans over to look
		e := ease((t - .1) / .35)
		p.x, p.rz, p.yaw, p.ex, p.ey = -46*e, -.15*e, -.8*e, -e, -.4*e
		p.l = .9
	case t < 1.9: // oh no
		p.y, p.q = hop(30, (t-1.2)/.5)
		p.l, p.r = 2.5+.12*sin(t*24), 2.5-.12*sin(t*24)
		s.wide = 1
	default:
		s.worry(p, t)
		p.q += .05 * s.g.x
	}
}

func battery(s *show, p *pose, t, b float64) {
	s.brow = .6
	k := .45 + .25*sin(t*.9)
	if t < 1 {
		k = ease(t / .9)
	}
	if u := t - 8.2; u > 0 && u < .7 { // nods off, starts up again
		k = 1
	} else if u >= .7 && u < 1.3 {
		k, s.wide = 0, .5
	}
	p.q = 1 - .15*k
	p.l, p.r = .12+.1*sin(t*1.3), .12+.1*sin(t*1.3)
	p.rz = -.08*k + .03*sin(t*1.1)
	p.ey = .5 * k
	s.sleepy = .3 + .4*k
	if v := s.g.x; v > .1 {
		p.q += .05 * v
		p.l, p.r = .25+.35*v, .25+.35*v
	}
	s.snore(t, 3.8, 1.1)
}

// snore sends up a z every so often.
func (s *show) snore(t, from, every float64) {
	if n := int((t - from) / every); t > from && n >= s.burst && t < s.sc.leave-1.1 {
		s.burst = n + 1
		s.bits = append(s.bits, bit{x: s.in[0] + 120, y: s.in[1] - 330, vx: 38, vy: -62, vp: 2, w: .42 + .16*float64(n%3), s: zed(s), g: -6, life: 2, front: true})
	}
}

func smoke(s *show, p *pose, t, b float64) {
	s.brow, s.wide = 1, 1
	if t < .35 {
		p.q = 1 - .2*ease(t/.3)
		return
	}
	w := 1.0
	if t > 7 {
		w = .55
	}
	p.x = 74 * w * sin(t*5.2) // runs about with its hands in the air
	p.y = 26 * w * math.Abs(sin(t*10.4))
	p.rz = .13 * w * math.Cos(t*5.2)
	p.yaw = .6 * w * math.Cos(t*5.2)
	p.l, p.r = 2.55+.35*sin(t*22), 2.55+.35*sin(t*22+2)
	p.q = 1 + .04*sin(t*21)
	if t > 4.2 && sin(t*1.4) > .3 {
		p.ex, p.ey = -.9, -.3
	}
	if n := int(t / .42); n >= s.burst && t < s.sc.leave-1.6 { // smoke
		s.burst = n + 1
		s.bits = append(s.bits, bit{x: 180 + (s.rnd.Float64()-.5)*90, y: 130, vx: (s.rnd.Float64() - .5) * 40, vy: -45, vp: 1, w: .5 + .4*s.rnd.Float64(), s: s.a.cloud, g: -20, life: 1.8})
	}
}

func leak(s *show, p *pose, t, b float64) {
	s.brow, s.wide = 1, .8
	if t < .35 {
		p.q = 1 - .18*ease(t/.3)
		return
	}
	c := t * 4.4 // hops from one foot to the other, out of the water
	p.y, p.q = hop(40, frac(c/math.Pi))
	p.x = 34 * sin(c)
	p.rz = .12 * sin(c)
	p.l, p.r = 2.1+.4*sin(t*16), 2.1-.4*sin(t*16)
	p.ey = -.6 * math.Max(0, sin(t*1.7))
	if n := int(t / .11); n >= s.burst && t < s.sc.leave-1.2 {
		s.burst = n + 1
		s.bits = append(s.bits, bit{x: 40 + s.rnd.Float64()*(W-80), y: -30, vy: 160, w: .3 + .4*s.rnd.Float64(), s: s.a.drop, g: 900, life: 1.35, front: s.rnd.Intn(2) == 0})
	}
}

func washer(s *show, p *pose, t, b float64) {
	switch {
	case t < 1: // shakes like the last spin
		p.x, p.rz, p.q = 7*sin(t*52), .035*sin(t*47), 1+.03*sin(t*40)
		p.l, p.r = .8, .8
	case t < 1.5:
		p.y, p.q = hop(70, (t-1)/.5)
		p.l, p.r = 2.5, 2.5
		s.glad = true
	default:
		s.chat(p, t)
	}
	if s.burst == 0 && t > 1 {
		s.burst++
		s.float(s.a.star, 10, 175, 205, .45)
	}
}

func dishes(s *show, p *pose, t, b float64) {
	e := ease(t / .5)
	p.q = 1 + .07*e + .02*sin(t*4) // chest out
	p.l, p.r = .75*e, .75*e        // hands on hips
	p.rz = .06 * sin(t*3.1)
	p.yaw = .3 * sin(t*3.1)
	if t > 2.6 {
		s.point(p, t)
	}
	s.glad = t > .9 && t < 2.6
	if n := int(t / .5); n >= s.burst && n < 7 {
		s.burst = n + 1
		s.float(s.a.star, 3, 180, 230, .5)
	}
}

func hello(s *show, p *pose, t, b float64) {
	if b < 0 {
		p.q = 1.04 - .18*ease((t-.15)/.35)
		return
	}
	if b < 4 {
		p.y, p.q = hop(70, frac(b))
		p.l, p.r = 1.3, 2.5+.45*sin(t*12)
		p.rz = .08 * sin(b*math.Pi)
		s.glad = true
	} else {
		p.r = 2.45 + .4*sin(t*12)
		p.rz += .05
	}
	if n := int(b); n >= s.burst && n < 5 && len(s.a.prop) > 0 {
		s.burst = n + 1
		s.float(s.a.prop[0], 4, s.in[0], s.in[1]-300, .17)
	}
}

// plane is where the little plane is: across the sky, around behind Zuzu, and down beside the words.
func (s *show) plane(t float64) (x, y, size, tilt float64) {
	at := func(t float64) (float64, float64, float64) {
		pt := [][3]float64{{-160, 560, .7}, {330, 300, .9}, {830, 110, .75}, {1180, 230, .55}, {1010, 330, .45}, {640, 210, .6}, {330, 130, .8}, {190, 205, .95}, {190, 205, .95}}
		u := math.Max(0, math.Min(float64(len(pt)-1)-.001, (t-.25)/.56))
		i := int(u)
		f := u - float64(i)
		g := func(k int) [3]float64 { return pt[max(0, min(len(pt)-1, k))] }
		var o [3]float64
		for c := range o { // a smooth curve through the points
			a, b, d, e := g(i - 1)[c], g(i)[c], g(i + 1)[c], g(i + 2)[c]
			o[c] = .5 * (2*b + (d-a)*f + (2*a-5*b+4*d-e)*f*f + (3*b-a-3*d+e)*f*f*f)
		}
		return o[0], o[1], o[2]
	}
	x, y, size = at(t)
	x2, y2, _ := at(t + .05)
	if d := math.Hypot(x2-x, y2-y); d > .5 {
		tilt = math.Max(-.7, math.Min(.7, (y2-y)/20)) * math.Min(1, d/12)
		if x2 < x {
			tilt = -tilt
		}
	}
	if x2 < x && t < 4.2 {
		size = -size // seen from the other side
	}
	return
}

// float sends up a few small pictures: hearts, glints.
func (s *show) float(g *sprite, n int, x, y, k float64) {
	for i := 0; i < n; i++ {
		s.bits = append(s.bits, bit{x: x + (s.rnd.Float64()-.5)*330, y: y + (s.rnd.Float64()-.5)*90, vx: (s.rnd.Float64() - .5) * 90, vy: -90 - 120*s.rnd.Float64(),
			ph: s.rnd.Float64() * 6, vp: 3, w: k * (.6 + .7*s.rnd.Float64()), s: g, g: -30, life: 1.3 + .8*s.rnd.Float64(), front: s.rnd.Intn(2) == 0})
	}
}

// tickle: wriggles with laughter, hands over the belly.
func tickle(s *show, p *pose, t, b float64) {
	k := ease(t/.12) * (1 - .55*ease((t-2)/1.4))
	p.rz = .13 * sin(t*21) * k
	p.x = 15 * sin(t*21+1) * k
	p.yaw = .55 * sin(t*13) * k
	p.q = 1 - .07*k + .07*k*sin(t*29)
	p.l, p.r = .75+.5*k*sin(t*24), .75-.5*k*sin(t*24)
	p.y = 24 * k * math.Abs(sin(t*10.5))
	s.glad = t < 3.2
	if s.burst == 0 && t > .1 {
		s.burst++
		s.float(s.a.star, 12, s.in[0], s.in[1]-250, .5)
	}
}

// again: bounces with both hands up, and claps for more.
func again(s *show, p *pose, t, b float64) {
	u := t / beatLen
	switch {
	case u < 5:
		p.y, p.q = hop(92-9*math.Floor(u), frac(u))
		p.l, p.r = 2.55+.35*sin(t*15), 2.55-.35*sin(t*15)
		p.rz = .1 * sin(u*math.Pi)
		s.glad = true
	default: // claps
		c := .5 + .5*sin(t*19)
		p.l, p.r = 1.05+.55*c, 1.05+.55*c
		p.q = 1.02 - .05*c
		p.x = 0
	}
	if n := int(u); n >= s.burst && n < 5 {
		s.burst = n + 1
		s.pop(16, s.in[0], s.in[1]-20, -math.Pi/2, 2.4, 900)
	}
}

// flip: gets low, leaps, turns right over in the air and lands.
func flip(s *show, p *pose, t, b float64) {
	const up, air = .22, .82
	u := (t - up) / air
	switch {
	case u < 0:
		p.q = 1 - .24*ease(t/up)
		p.l, p.r = .3, .3
	case u < 1:
		p.y = 4 * 190 * u * (1 - u)
		p.q = 1 + .06*math.Abs(1-2*u)
		p.spin = -2 * math.Pi * ease(u*1.12-.06)
		p.l, p.r = 1.3+1.3*u, 1.3+1.3*u
		s.glad = true
	default: // lands, proud of itself
		v := t - up - air
		p.q = 1 - .2*math.Exp(-v*9)
		p.l, p.r = 2.5+.2*sin(t*12), 2.5-.2*sin(t*12)
		s.glad = true
		if s.burst == 0 {
			s.burst++
			s.pop(50, s.in[0], s.in[1]-10, -math.Pi/2, 3, 1300)
			s.float(s.a.star, 8, s.in[0], s.in[1]-280, .5)
		}
	}
}

// next goes from one answer straight into another: Zuzu carries on from where it is.
func (s *show) next(sc *scene) {
	s.sc, s.t, s.burst, s.poke, s.words, s.went, s.asks = sc, 0, 0, -9, nil, true, nil
	if s.ft > 0 {
		s.ft = .001 // the finger is still there
	}
	s.blink = 1.5
	s.coins, s.poked = 0, 0
	s.layout(sc.head, sc.sub)
	s.ask(sc.ask)
}

// purr: eyes shut, leans into the hand and hums.
func purr(s *show, p *pose, t, b float64) {
	e := ease(t / .4)
	p.rz = (.13*s.lean + .012*sin(t*47)) * e
	p.x = (22*s.lean + 1.6*sin(t*61)) * e
	p.q = 1 - .05*e + .025*sin(t*3.2)
	p.l, p.r = .55+.12*sin(t*3.2), .55+.12*sin(t*3.2+.5)
	s.glad = true
	if n := int(t / .45); n >= s.burst && t < s.sc.settle {
		s.burst = n + 1
		s.float(s.a.heart, 2, s.in[0]+60*s.lean, s.in[1]-290, .55)
	}
}

// hug: comes close with both arms around you.
func hug(s *show, p *pose, t, b float64) {
	e := ease((t - .22) / .35)
	o := ease(t/.2) * (1 - e) // opens the arms first
	p.zoom = 1 + .3*e
	p.l, p.r = 1.9*o+1.12*e, 1.9*o+1.12*e
	p.q = 1 + .04*o - .05*e + .02*e*sin(t*4)
	p.rz = .05 * e * sin(t*2.6)
	s.glad = true
	if n := int(t / .4); n >= s.burst && t < s.sc.settle {
		s.burst = n + 1
		s.float(s.a.heart, 3, s.in[0], s.in[1]-330, .7)
	}
}

func dizzy(s *show, p *pose, t, b float64) {
	k := 1 - .45*ease((t-1.6)/1.6)
	p.rz = .2 * k * sin(t*4.4)
	p.x = 34 * k * sin(t*4.4-.7)
	p.q = 1 - .06*k + .04*k*sin(t*8.8)
	p.l, p.r = .5+.4*sin(t*4.4+1), .5-.4*sin(t*4.4+1)
	p.ex, p.ey = .9*math.Cos(t*9), .9*sin(t*9) // the eyes go round
	p.yaw = .4 * sin(t*4.4)
	s.sleepy = .2
}

func grumpy(s *show, p *pose, t, b float64) {
	s.brow = -1
	e := ease(t / .3)
	p.yaw, p.x = .95*e, 26*e // turns its back on you
	p.ex, p.ey = .8*e, -.2*e
	p.l, p.r = 1.08*e, 1.08*e
	p.q = 1 - .06*e + .05*s.g.x
	p.rz = .05*e + .03*sin(t*18)*math.Max(0, 1-t*1.2)
	s.sleepy = .18 * e
	if t > 1.9 { // peeks at you
		u := ease((t - 1.9) / .3)
		p.ex, p.yaw = .8-1.5*u, .95-.45*u
	}
}

func forgive(s *show, p *pose, t, b float64) {
	switch {
	case t < 1.1:
		e := 1 - ease(t/1.1)
		p.yaw, p.x, p.l, p.r = .5*e, 26*e, .4+.6*e, .4+.6*e
		p.ey = .35
		p.rz = .06
	default:
		p.y, p.q = hop(42, frac((t-1.1)/.5))
		p.l, p.r = 2.2+.35*sin(t*14), 2.2-.35*sin(t*14)
		s.glad = true
		if t > 2.1 {
			p.y, p.q = 0, 1.01
		}
		if s.burst == 0 {
			s.burst++
			s.float(s.a.heart, 9, s.in[0], s.in[1]-300, .6)
		}
	}
}

func wake(s *show, p *pose, t, b float64) {
	switch {
	case t < 1.6: // a yawn
		u := sin(math.Min(1, t/1.5) * math.Pi)
		s.yawn, s.sleepy = u, .6+.25*u
		p.r = .1 + 1.9*u
		p.q = .95 + .1*u
		p.rz = -.05 * u
	case t < 2.5: // who is there?
		s.sleepy = .12
		p.ex, p.yaw = .7*sin((t-1.6)*7), .4*sin((t-1.6)*7)
	default:
		s.sleepy = .12 + .55*ease((t-2.5)/1)
		p.rz = .06 * sin(t*1.6)
		p.q = .97
	}
}

func uneasy(s *show, p *pose, t, b float64) { s.brow = 1; s.worry(p, t) }

func cold(s *show, p *pose, t, b float64) {
	k := .6 + .4*sin(t*2.3)
	p.x = 4 * k * sin(t*66)
	p.rz = .018 * k * sin(t*59)
	p.q = .95 + .012*sin(t*5)
	p.l, p.r = 1.12+.1*sin(t*15), 1.12-.1*sin(t*15) // rubs its hands
	s.brow = .5
	if n := int(t / .16); n >= s.burst && t < s.sc.leave-.6 { // snow
		s.burst = n + 1
		s.bits = append(s.bits, bit{x: 40 + s.rnd.Float64()*(W-80), y: -20, vy: 170 + 90*s.rnd.Float64(), vp: 2, w: .3 + .4*s.rnd.Float64(), s: s.a.flake, life: 3.4, front: s.rnd.Intn(3) == 0})
	}
}

func hot(s *show, p *pose, t, b float64) {
	p.r = 2.05 + .5*sin(t*17) // fans itself
	p.l = .15
	p.q = .95 + .03*sin(t*8)
	p.rz = -.05 + .02*sin(t*2)
	if n := int(t / .7); n >= s.burst && t < s.sc.settle {
		s.burst = n + 1
		s.bits = append(s.bits, bit{x: s.in[0] - 150 + 300*float64(n%2), y: s.in[1] - 330, vx: -40 + 80*float64(n%2), vy: -60, w: .42, s: s.a.drop, g: 420, life: 1.1, front: true})
	}
}

// rain: looks up, then jumps in the puddles.
func rain(s *show, p *pose, t, b float64) {
	if t < s.sc.settle {
		if t < .8 {
			p.ey, p.ex, p.rz = -1, .3, .04
		} else {
			p.y, p.q = hop(52, frac((t-.8)/.62))
			p.rz = .09 * sin((t-.8)/.62*math.Pi)
			s.glad = true
		}
		p.l, p.r = 1.5+.4*sin(t*8), 1.05+.14*sin(t*5)
	}
	if n := int(t / .05); n >= s.burst && t < s.sc.leave-.5 {
		s.burst = n + 1
		s.bits = append(s.bits, bit{x: s.rnd.Float64() * W, y: -30, vx: -40, vy: 620 + 260*s.rnd.Float64(), w: .16 + .2*s.rnd.Float64(), s: s.a.drop, g: 500, life: 1.5, front: s.rnd.Intn(4) == 0})
	}
}

func five(s *show, p *pose, t, b float64) {
	const hit = .62
	switch {
	case t < .4: // winds up
		e := ease(t / .4)
		p.r, p.q, p.rz = 2.9*e, 1-.08*e, .08*e
	case t < hit:
		e := ease((t - .4) / (hit - .4))
		p.r, p.zoom, p.q, p.rz = 2.9-.9*e, 1+.16*e, .92+.14*e, .08-.18*e
	default:
		u := t - hit
		p.zoom = 1 + .16*math.Exp(-u*3)
		p.r = 2 + .5*(1-math.Exp(-u*5)) + .25*sin(t*12)
		p.l = 2.3 - .25*sin(t*12)
		if u < 1 {
			p.y, p.q = hop(60, frac(u/.5))
		}
		if s.burst == 0 {
			s.burst++
			s.pop(46, s.in[0]+190, s.in[1]-300, -math.Pi/2, 6.2, 900)
			s.float(s.a.star, 7, s.in[0]+190, s.in[1]-300, .6)
		}
	}
	s.glad = true
}

func okay(s *show, p *pose, t, b float64) { // two nods, and a hand to the head
	p.r = 2.15 * ease(t/.2)
	n := math.Max(0, sin(t*11)) * (1 - ease((t-1)/.2))
	p.ey, p.q = .8*n, 1-.06*n
	p.rz = .05
}

func thanks(s *show, p *pose, t, b float64) {
	switch {
	case t < 1: // the power comes back
		e := ease(t / .9)
		s.sleepy = .6 * (1 - e)
		p.q = .86 + .2*e
		p.l, p.r = .1+.9*e, .1+.9*e
		p.x = 3 * e * sin(t*58)
	case t < 2:
		p.y, p.q = hop(84, frac((t-1)/.5))
		p.l, p.r = 2.6, 2.6
		s.glad = true
	default:
		s.chat(p, t)
		s.glad = t > 3
	}
	if s.burst == 0 && t > 1 {
		s.burst++
		s.float(s.a.heart, 8, s.in[0], s.in[1]-300, .55)
		s.float(s.a.star, 8, 180, 210, .45)
	}
}

func relief(s *show, p *pose, t, b float64) {
	switch {
	case t < 1.3: // breathes in, and out
		p.q = 1 + .1*sin(math.Min(1, t/.55)*math.Pi/2) - .19*ease((t-.55)/.5)
		p.l, p.r = .2+.6*ease(t/.5), .2+.6*ease(t/.5)
		s.brow = 1 - ease(t/.9)
		p.ey = -.3
	case t < 1.8: // wipes its brow
		p.r = 2.7
		p.rz = -.07
		s.glad = true
	default:
		s.chat(p, t)
		p.rz += .03 * sin(t*2)
		s.glad = t < 3.4
	}
}

// station is one position of the prayer: from when, how tall, how far down, both arms, the eyes shut, the head to its right (-1) or left.
type station struct{ at, q, bow, arms, shut, yaw float64 }
