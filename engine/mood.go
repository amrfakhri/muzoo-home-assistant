// How things are at home, the way every pet shows it. Its own way is in traits.go; together they take every second turn.
package main

import "math"

var mood = "" // worry, music, night, or nothing special

var athome = map[string]habit{
	"worry": {5.2, func(s *show, p *pose, m *limb, u, e float64) { // looks around, hands together, and asks you with its eyes
		k := ease(u/.5) * (1 - ease((u-4.3)/.6))
		look := wave(math.Min(u, 3.1), 2.03)
		p.yaw += .32 * look * k
		p.ex, p.ey = .8*look*k, -.25*k
		p.l, p.r = p.l+(.95+.1*wave(u, 7))*k, p.r+(.95-.1*wave(u, 7))*k
		p.x += 5 * wave(u, 2.03) * k
		p.q -= .05 * k
		s.brow, s.wide = .95*k, .25*k
		m.ear0, m.ear1, m.tail = m.ear0+.4*k, m.ear1+.4*k, m.tail+.35*k
		m.leaf, m.top = m.leaf+.2*k, m.top+.2*k
	}},
	"night": {4.6, func(s *show, p *pose, m *limb, u, e float64) { // a long yawn, and it settles again
		k := math.Sin(math.Min(1, u/4.6) * math.Pi)
		s.yawn = .85 * ease((u-1)/.5) * (1 - ease((u-2.6)/.5))
		s.sleepy = .6 * k
		s.calm = u > 3 && u < 4.2
		p.q += .05*ease((u-.8)/.6)*(1-ease((u-2.6)/.5)) - .05*bump(u, 2.7, 4.6, .4)
		p.l += .8 * k
		m.ear0, m.ear1 = m.ear0+.25*k, m.ear1+.25*k
	}},
	"music": {6, func(s *show, p *pose, m *limb, u, e float64) { // dances
		jumpy(p, u, 17, .5, e)
		p.rz += .1 * wave(u, 2*math.Pi) * e
		p.x += 20 * wave(u, math.Pi) * e
		p.l += (1.2 + .8*wave(u, 2*math.Pi)) * e
		p.r += (1.2 - .8*wave(u, 2*math.Pi)) * e
		s.glad = u > .3 && u < 5.6
		m.ear0, m.ear1 = m.ear0+.2*wave(u, 4*math.Pi)*e, m.ear1-.2*wave(u, 4*math.Pi)*e
		m.tail, m.tip = m.tail+.25*wave(u, 4*math.Pi)*e, m.tip+.3*wave(u, 4*math.Pi+.5)*e
		if u > .3 && u < 5.2 && every(s, u, .55) {
			d := float64(beatN%2*2 - 1)
			s.bits = append(s.bits, bit{x: s.in[0] + d*215, y: s.in[1] - 340, vx: d * 34, vy: -66, vp: 3, w: .62, s: noteS, life: 1.9, front: true})
		}
	}},
}
