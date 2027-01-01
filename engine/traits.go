// Who each pet is: how it answers a touch, somebody coming home, music, the night, and trouble at home. One row for each pet.
// A new pet needs a row here and its habits. Whatever a row leaves out is done the way all of them do it.
package main

import "math"

type trait struct {
	touch act // on top of a hug, a stroke or a tickle: u goes on for as long as the finger does
	home  habit
	music habit
	night habit
	worry habit
}

type act = func(s *show, p *pose, m *limb, u, e float64)

// one moment that is over soon, such as somebody coming home. It has no place in the row of habits.
const passing = 99

var once habit

// bump is there from one moment to another, and soft at both ends.
func bump(u, from, to, soft float64) float64 {
	return ease((u-from)/soft) * (1 - ease((u-to+soft)/soft))
}

// notes come out left and right, one for each beat.
func notes(s *show, u, long float64) {
	if u > .3 && u < long-.8 && every(s, u, .6) {
		d := float64(beatN%2*2 - 1)
		s.bits = append(s.bits, bit{x: s.in[0] + d*205, y: s.in[1] - 340, vx: d * 34, vy: -66, vp: 3, w: .6, s: noteS, life: 1.9, front: true})
	}
}

var zzz *sprite

// zed is the letter of somebody asleep.
func zed(s *show) *sprite {
	if f := s.a.fonts["big"]; zzz == nil && f != nil {
		return f.glyph['z']
	}
	return zzz
}

// sleeping lets its breath be seen.
func sleeping(s *show, u, from, long float64) {
	if zed(s) != nil && u > from && u < long-1.2 && every(s, u, .95) {
		s.bits = append(s.bits, bit{x: s.in[0] + 125, y: s.in[1] - 335, vx: 36, vy: -58, vp: 2, w: .4 + .14*float64(beatN%3), s: zed(s), g: -6, life: 2, front: true})
	}
}

const beatT = 2 * math.Pi / 1.1 // two steps of a dance

var traits = map[string]trait{
	"fluffy": { // warm and musical
		touch: func(s *show, p *pose, m *limb, u, e float64) { // rocks with you
			p.rz += .07 * wave(u, 3.4) * e
			p.x += 14 * wave(u, 3.4) * e
		},
		home: habit{3.4, func(s *show, p *pose, m *limb, u, e float64) { // waves with both arms
			jumpy(p, u, 44, .56, e*(1-ease((u-2.3)/.3)))
			p.l, p.r = p.l+(2+.4*wave(u, 13))*e, p.r+(2-.4*wave(u, 13))*e
			s.glad = u > .3 && u < 3
		}},
		music: athome["music"],
		night: habit{5.6, func(s *show, p *pose, m *limb, u, e float64) { // hums itself to sleep
			p.rz += .06 * wave(u, 1.7) * e
			p.x += 12 * wave(u, 1.7) * e
			p.q -= .04 * e
			p.l, p.r = p.l+.55*e, p.r+.55*e
			s.calm = u > .8 && u < 5
			sleeping(s, u, 1.6, 5.6)
		}},
		worry: habit{4.8, func(s *show, p *pose, m *limb, u, e float64) { // holds its headphones and listens: what was that?
			p.l, p.r = p.l+(2.05+.05*wave(u, 9))*e, p.r+(2.05-.05*wave(u, 9))*e
			look := math.Max(-1, math.Min(1, 1.8*wave(u, 2.6)))
			p.ex, p.yaw, p.rz = .85*look*e, .4*look*e, p.rz+.06*look*e
			p.q -= .05 * e
			s.brow, s.wide = .95*e, .3*e
		}},
	},
	"cat": { // proud, curious, and awake when others sleep
		touch: func(s *show, p *pose, m *limb, u, e float64) { // no arms: it leans in, and only allows it
			p.l, p.r = p.l-.85*e, p.r-.85*e
			p.rz += (.12 + .02*wave(u, 2.6)) * e
			p.x += 20 * e
			m.tail, m.tip = m.tail-.3*e, m.tip+.5*wave(u, 2.2)*e
			m.ear0, m.ear1 = m.ear0+.18*e, m.ear1+.18*e
		},
		home: habit{4.4, func(s *show, p *pose, m *limb, u, e float64) { // saw you, looks away, and cannot help looking again
			a, b := bump(u, .2, 1.1, .15), bump(u, 1.1, 2.6, .25)
			s.wide = .6 * a
			p.yaw, p.ex, p.ey = -.75*b, -.95*b, -.3*b
			m.ear0, m.ear1 = m.ear0-.18*a, m.ear1-.18*a+.35*b // one ear stays with you
			m.tail, m.tip = m.tail-.42*e, m.tip+.45*wave(u, 5)*e
			s.glad = u > 2.9 && u < 4
			p.rz += .06 * bump(u, 2.7, 4.2, .3)
		}},
		music: habit{6, func(s *show, p *pose, m *limb, u, e float64) { // too cool to jump: head and tail keep the beat
			k := wave(u, beatT)
			p.rz += .055 * k * e
			p.x += 9 * k * e
			p.yaw += .35 * wave(u, beatT/4) * e
			m.tail, m.tip = m.tail-.16*k*e, m.tip+.6*k*e
			m.ear0, m.ear1 = m.ear0+.12*math.Max(0, k)*e, m.ear1+.12*math.Max(0, -k)*e
			s.calm = u > .7 && u < 5.2
			notes(s, u, 6)
		}},
		night: habit{5.4, func(s *show, p *pose, m *limb, u, e float64) { // the hour to hunt: low, still, and there it goes
			low := bump(u, .3, 3.5, .4)
			p.q -= .1 * low
			s.wide = .75 * low
			p.ex, p.ey = .8*wave(u, 1.5)*low, .3*low
			p.x += 3.5 * wave(u, 24) * bump(u, 2.3, 3.4, .2)
			m.tip += .55 * wave(u, 9) * low
			m.ear0, m.ear1 = m.ear0-.18*low, m.ear1-.18*low
			if u > 3.4 && u < 4.1 {
				k := math.Sin((u - 3.4) / .7 * math.Pi)
				p.y += 52 * k
				p.l, p.r = p.l+1.7*k, p.r+1.7*k
			}
			s.glad = u > 4.2 && u < 5
		}},
		worry: habit{5.2, func(s *show, p *pose, m *limb, u, e float64) { // walks up and down, ears flat
			k := wave(u, 2.42)
			p.x += 34 * k * e
			p.yaw += .5 * math.Cos(u*2.42) * e
			p.ex = .8 * math.Cos(u*2.42) * e
			p.q -= .05 * e
			s.brow = .9 * e
			m.ear0, m.ear1 = m.ear0+.5*e, m.ear1+.5*e
			m.tail, m.tip = m.tail+.3*e, m.tip+.5*wave(u, 11)*e
		}},
	},
	"puppy": { // loves you, and shows it with all it has
		touch: func(s *show, p *pose, m *limb, u, e float64) { // wags so much that it cannot stand still
			p.x += 7 * wave(u, 23) * e
			p.rz += .035 * wave(u, 23) * e
			m.tail += .45 * wave(u, 23) * e
			jumpy(p, u, 14, .36, e)
		},
		home: habit{4.2, func(s *show, p *pose, m *limb, u, e float64) { // you are back! You are back!
			p.x += 52 * wave(u, 5.2) * e
			p.yaw += .45 * math.Cos(u*5.2) * e
			jumpy(p, u, 58, .42, e)
			p.rz += .04 * wave(u, 25) * e
			p.l, p.r = p.l+1.2*e, p.r+1.2*e
			m.tail += .5 * wave(u, 25) * e
			m.ear0, m.ear1 = m.ear0+.4*wave(u, 15)*e, m.ear1+.4*wave(u, 15)*e
			s.glad = u > .2 && u < 3.8
		}},
		music: habit{6, func(s *show, p *pose, m *limb, u, e float64) { // twice as fast as the song
			jumpy(p, u, 22, .275, e)
			p.rz += .08 * wave(u, beatT) * e
			p.x += 15 * wave(u, beatT) * e
			m.tail += .45 * wave(u, 2*beatT) * e
			m.ear0, m.ear1 = m.ear0+.45*math.Max(0, wave(u, beatT))*e, m.ear1+.45*math.Max(0, -wave(u, beatT))*e
			s.glad = u > .3 && u < 5.5
			notes(s, u, 6)
		}},
		night: habit{5.8, func(s *show, p *pose, m *limb, u, e float64) { // turns round for the best place, and lies down there
			a, b := bump(u, .1, 2, .25), ease((u-1.9)/.5)*e
			p.yaw += .9 * wave(u, 6.6) * a
			p.x += 16 * math.Cos(u*6.6) * a
			p.q -= .13 * b
			p.rz += .05 * b
			s.calm = u > 2.3 && u < 5.3
			m.tail += .2 * bump(u, 3.4, 4.3, .2) * wave(u, 14) // a good dream
			sleeping(s, u, 2.6, 5.8)
		}},
		worry: habit{5, func(s *show, p *pose, m *limb, u, e float64) { // small, and asks you with its eyes and a paw
			p.q -= .08 * e
			p.ey = -.6 * e
			p.r += (.9 + .3*wave(u, 6)) * bump(u, 1.2, 4, .3)
			p.rz += .07 * bump(u, .5, 4.4, .4)
			s.brow = e
			m.tail += .45 * e
			m.ear0, m.ear1 = m.ear0-.12*e, m.ear1-.12*e
		}},
	},
}

var feels struct { // asked many times a second
	who, mood string
	list      []habit
}

// moody are the things this pet does while the home is like this: its own way first, then the way of all of them.
func moody() []habit {
	if feels.who == who && feels.mood == mood {
		return feels.list
	}
	h, all := traits[who], []habit{}
	switch mood {
	case "music":
		all = append(all, h.music)
		if who == "fluffy" { // the headphones were its idea
			all = append(all, habits[who][0])
		}
	case "worry":
		all = append(all, h.worry)
	case "night":
		all = append(all, h.night)
	}
	if a, ok := athome[mood]; ok && !(who == "fluffy" && mood == "music") && !(mood == "night" && (who == "owl" || who == "cat")) { // these two are not tired
		all = append(all, a)
	}
	k := all[:0]
	for _, a := range all {
		if a.act != nil {
			k = append(k, a)
		}
	}
	feels.who, feels.mood, feels.list = who, mood, k
	return k
}

// greets has the pet notice somebody who comes home, in its own way and without a word.
func greets(s *show) bool {
	h := traits[who].home
	if h.act == nil {
		return false
	}
	once, turn.kind, beatN = h, passing, -1
	turn.at, turn.last = s.t, s.t
	return true
}

func init() {
	// a hug, a stroke and a tickle are the same for all of them, and then each adds what it cannot hide
	for n, k := range map[string]float64{"hug": 1, "purr": .8, "tickle": .6} {
		sc, k := scenes[n], k
		if sc == nil {
			continue
		}
		all := sc.act
		sc.act = func(s *show, p *pose, t, b float64) {
			all(s, p, t, b)
			if h := traits[who].touch; h != nil && !unmoved {
				h(s, p, &want, t, k*ease((t-.15)/.35)*(1-ease((t-s.sc.settle+.35)/.35)))
			}
		}
	}
	// "Welcome home": the greeting is its own, the arms for you and the words are the same
	if sc := scenes["welcome"]; sc != nil {
		all := sc.act
		sc.act = func(s *show, p *pose, t, b float64) {
			h, own := traits[who].home, *p
			all(s, p, t, b)
			if u := t - .45; h.act != nil && !unmoved && u > 0 && u < h.long {
				s.wide, s.glad = 0, false
				*p = own
				h.act(s, p, &want, u, ease(u/.3)*(1-ease((u-h.long+.4)/.4)))
			}
		}
	}
}
