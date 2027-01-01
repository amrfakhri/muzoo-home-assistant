// Alerts that only the web pet has. Their words come from the page.
package main

var others = []scene{
	{name: "stuck", head: "The robot is stuck!", sad: true, tint: [3]float64{1.25, .78, .5}, settle: 5.6, leave: 11.5, act: puzzled},
	{name: "warm", head: "Too warm in here!", sad: true, tint: [3]float64{.42, .9, 1.35}, settle: 5.6, leave: 11.5, act: sweating},
	{name: "air", head: "Time for fresh air!", mild: true, tint: [3]float64{.78, 1.05, .6}, settle: 5.4, leave: 11.5, act: stuffy},
	{name: "raining", head: "Rain! Window open!", sad: true, tint: [3]float64{.45, .7, 1.3}, settle: 5.6, leave: 11.5, act: drizzled},
}

// puzzled pushes against something that does not move, like the robot does.
func puzzled(s *show, p *pose, t, b float64) {
	s.brow = 1
	switch {
	case t < 1:
		e := ease((t - .1) / .35)
		p.x, p.rz, p.yaw, p.ex, p.ey = -40*e, -.12*e, -.7*e, -e, .3*e
	case t < 3.6: // push, push
		k := .5 - .5*sin((t-1)*7+1.57)
		p.x, p.rz = -40-26*k, -.08-.08*k
		p.l, p.r = 1.3, 1.5
		p.ex, p.yaw = -1, -.7
		p.q = 1 - .04*k
	case t < 4.3: // it will not
		p.y, p.q = hop(26, (t-3.6)/.5)
		s.wide = 1
		p.l, p.r = 2.1, 2.1
	default:
		s.worry(p, t)
	}
}

// sweating fans itself.
func sweating(s *show, p *pose, t, b float64) {
	s.brow = .8
	p.r = 2.25 + .45*sin(t*13)
	p.l = .35
	p.rz = .06 * sin(t*1.7)
	p.q = 1 - .03*sin(t*3.1)
	p.ex, p.ey = -.7+.7*ease((t-1.4)/.3), -.2
	if n := int(t / 1.15); t > .8 && n >= s.burst && t < s.sc.leave-1.2 {
		s.burst = n + 1
		side := float64(n%2*2 - 1)
		s.bits = append(s.bits, bit{x: s.in[0] + side*118, y: s.in[1] - 300, vx: side * 40, vy: -90, w: .5, s: s.a.drop, g: 300, life: 1.2, front: true})
	}
}

// stuffy gets sleepy, takes a deep breath, and wants the window open.
func stuffy(s *show, p *pose, t, b float64) {
	u := t - 1.2
	for u > 5 {
		u -= 5
	}
	switch {
	case t < 1.2:
		p.ex, p.ey, p.yaw = -.9*ease(t/.3), -.3, -.5*ease(t/.3)
	case u < 2.3: // nearly nods off
		k := ease(u / 1.2)
		s.sleepy, p.q, p.rz, p.ey = .75*k, 1-.1*k, -.07*k, .5*k
		s.yawn = ease((u-1)/.3) * (1 - ease((u-1.9)/.3))
	default: // breathes in, and out
		k := ease((u-2.3)/.5) * (1 - ease((u-4)/.6))
		p.q = 1 + .09*k
		p.l, p.r = .4+1.2*k, .4+1.2*k
		p.ey = -.6 * k
	}
}

// drizzled holds its hands over its head and looks up.
func drizzled(s *show, p *pose, t, b float64) {
	s.brow = 1
	k := ease((t - .3) / .3)
	p.l, p.r = 2.55*k+.06*sin(t*9), 2.55*k+.06*sin(t*9+1)
	p.q = 1 - .06*k
	p.x = 22 * sin(t*3.4)
	p.rz = .06 * sin(t*3.4+.8)
	p.ey = -.9 * k
	if t > 2 && sin(t*1.5) > .2 {
		p.ex, p.yaw = -.9, -.5
	}
	if n := int(t / .5); t > .3 && n >= s.burst && t < s.sc.leave-1.4 {
		s.burst = n + 1
		at := float64(n*67%240 - 120)
		s.bits = append(s.bits, bit{x: s.in[0] + at, y: s.in[1] - 520, vy: 120, w: .5, s: s.a.drop, g: 420, life: .95, front: true})
	}
}
