// What the weather outside does to the pet: one more habit among its own, without words or sound.
package main

import "math"

var sky = "" // rain, snow, storm, wind, hot, cold, sun, or nothing special

// every is true once each so many seconds.
func every(s *show, u, step float64) bool {
	n := int(u / step)
	if n == beatN {
		return false
	}
	beatN = n
	return true
}

var skies = map[string]habit{
	"rain": {6, func(s *show, p *pose, m *limb, u, e float64) { // hands over its head
		p.l, p.r = p.l+(2.1+.06*wave(u, 9))*e, p.r+(2.1+.06*wave(u, 8))*e
		p.q -= .05 * e
		p.x += 16 * wave(u, 3.2) * e
		p.ey = -.8 * e
		m.ear0, m.ear1 = m.ear0+.25*e, m.ear1+.25*e
		if u > .5 && u < 4.9 && every(s, u, .3) {
			s.bits = append(s.bits, bit{x: s.in[0] + (s.rnd.Float64()-.5)*430, y: s.in[1] - 490, vy: 150, w: .3 + .2*s.rnd.Float64(), s: s.a.drop, g: 480, life: .85 + .2*s.rnd.Float64(), front: s.rnd.Intn(2) == 0})
		}
	}},
	"snow": {6.4, func(s *show, p *pose, m *limb, u, e float64) { // looks up, and tries to catch one
		p.ey, p.ex = -.85*e, .5*wave(u, 1.6)*e
		p.yaw += .25 * wave(u, 1.6) * e
		k := math.Pow(math.Max(0, wave(u, 1.9)), 2)
		p.r += 2 * k * e
		p.y += 16 * k * e
		s.glad = u > 4.4 && u < 6
		if u < 4 && every(s, u, .24) {
			s.bits = append(s.bits, bit{x: s.in[0] + (s.rnd.Float64()-.5)*560, y: s.in[1] - 590, vy: 125 + 60*s.rnd.Float64(), vp: 2, ph: s.rnd.Float64() * 6, w: .4 + .35*s.rnd.Float64(), s: s.a.flake, life: 3, front: s.rnd.Intn(2) == 0})
		}
	}},
	"storm": {5.6, func(s *show, p *pose, m *limb, u, e float64) { // a fright, and then it peeks out
		k := ease(u/.12) * (1 - ease((u-3.2)/.8))
		p.y += 34 * math.Max(0, math.Sin(math.Min(1, u/.35)*math.Pi))
		p.q -= .1 * k
		p.l, p.r = p.l+2*k, p.r+2*k
		p.x += 2.5 * wave(u, 41) * k
		s.wide, s.brow = .9*k, k
		p.ex = .9 * wave(u, 2.4) * ease((u-1.6)/.4) * e
		m.ear0, m.ear1, m.tail = m.ear0+.5*k, m.ear1+.5*k, m.tail+.3*k
	}},
	"wind": {6, func(s *show, p *pose, m *limb, u, e float64) { // leans against it
		k := (.75 + .25*wave(u, 2.9)) * e
		p.rz -= .15 * k
		p.x += 26 * k
		p.ex, p.yaw = -.6*k, -.3*k
		p.l, p.r = p.l+.3*k, p.r+(1.1+.2*wave(u, 11))*k
		m.ear0, m.ear1 = m.ear0-(.3+.12*wave(u, 17))*k, m.ear1+(.45+.15*wave(u, 17))*k
		m.tail, m.tip = m.tail+.15*wave(u, 9)*k, m.tip+.4*wave(u, 13)*k
		m.leaf, m.top = m.leaf+(.4+.2*wave(u, 15))*k, m.top+(.25+.12*wave(u, 15))*k
	}},
	"hot": {6, func(s *show, p *pose, m *limb, u, e float64) { // fans itself
		p.r += (1.9 + .45*wave(u, 13)) * e
		p.q -= .03 * wave(u, 3.1) * e
		p.rz += .05 * wave(u, 1.7) * e
		s.sleepy = .45 * e
		m.ear0, m.ear1 = m.ear0+.2*e, m.ear1+.2*e
		if u > .8 && u < 4.8 && every(s, u, 1) {
			d := float64(beatN%2*2 - 1)
			s.bits = append(s.bits, bit{x: s.in[0] + d*118, y: s.in[1] - 300, vx: d * 40, vy: -90, w: .45, s: s.a.drop, g: 300, life: 1.2, front: true})
		}
	}},
	"cold": {6, func(s *show, p *pose, m *limb, u, e float64) { // shivers, and rubs its arms warm
		k := e * (1 - ease((u-4.4)/.6))
		p.x += 3 * wave(u, 43) * k
		p.rz += .012 * wave(u, 37) * k
		p.q -= .06 * k
		p.l, p.r = p.l+(.9+.35*wave(u, 15))*k, p.r+(.9-.35*wave(u, 15))*k
		s.brow = .6 * k
		s.glad = u > 4.8 && u < 5.8
	}},
	"sun": {6, func(s *show, p *pose, m *limb, u, e float64) { // stretches towards it
		k := math.Sin(math.Min(1, u/6) * math.Pi)
		p.l, p.r = p.l+1.9*k, p.r+1.9*k
		p.q += .05 * k
		p.ey = -.6 * e
		p.rz += .05 * wave(u, 2.4) * e
		s.calm = u > .9 && u < 4.2
		s.glad = u >= 4.2 && u < 5.6
		m.ear0, m.ear1, m.tail = m.ear0-.12*k, m.ear1-.12*k, m.tail-.2*k
	}},
}

// ways are the pet's own habits, one for the weather, and one for how things are at home.
func ways() []habit {
	list := habits[who]
	if len(list) == 0 {
		return list
	}
	list = list[:len(list):len(list)]
	if h, ok := skies[sky]; ok {
		list = append(list, h)
	}
	return append(list, moody()...)
}
