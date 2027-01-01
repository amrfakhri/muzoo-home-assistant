// A finger that strokes the pet: its head makes it purr, its belly makes it giggle, for as long as the hand goes on.
package main

import "math"

const enough = 150 // so far a finger goes before it is a stroke and not a touch

var hand struct {
	x, y, path float64
	where      string
}

func init() {
	t := *scenes["tickle"]
	t.stay = true
	t.act = func(s *show, p *pose, u, b float64) {
		tickle(s, p, u, b)
		s.glad = u < s.sc.leave-.6
		if n := int(u / .7); n > s.burst && u < s.sc.settle {
			s.burst = n
			s.float(s.a.star, 3, s.in[0], s.in[1]-250, .5)
		}
	}
	scenes["tickle"] = &t
}

// lay is where the finger comes down, stroke where it goes. A stroke answers only while nothing else is going on.
func (g *stage) lay(x, y float64) { hand.x, hand.y, hand.path = x, y, 0 }

func (g *stage) stroke(x, y, now float64) {
	s, d := g.s, math.Hypot(x-hand.x, y-hand.y)
	hand.x, hand.y = x, y
	n := s.sc.name
	if n != "idle" && n != "hug" && n != "purr" && n != "tickle" || !s.on(x, y) || s.t > s.sc.leave {
		return
	}
	to := "purr"
	if y > s.in[1]-150 && !g.calm {
		to = "tickle"
	}
	if to != hand.where {
		hand.where, hand.path = to, 0
	}
	if hand.path += d; hand.path < enough || n == to {
		return
	}
	for n, long := range map[string]float64{"purr": 1.9, "tickle": 1.5} {
		if g.mouth[n] == nil { // the pet's own sound
			g.size[n] = long
		}
	}
	if g.plain {
		g.play(to, now, " ", "", "")
	} else {
		g.play(to, now)
	}
	if g.mouth[to] == nil { // with words play has said it
		g.say(to, now)
	}
}
