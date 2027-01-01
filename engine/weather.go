// What is in the air around the pet while it shows the weather: clouds, rain, lightning, snow, wind, sun, heat and frost.
// Everything follows from the time alone, so it costs little and is the same on every screen.
package main

import (
	"math"
	"slices"
)

var (
	airS = map[string]*sprite{} // its pictures
	air  struct {
		kind  string
		u, k  float64 // since it began, and how much of it there is
		drawn float64
		fresh bool
	}
)

func init() {
	for n, h := range skies { // the pet's own movement brings its weather along
		act := h.act
		skies[n] = habit{h.long, func(s *show, p *pose, m *limb, u, e float64) {
			air.kind, air.u, air.k, air.fresh = n, u, e, true
			act(s, p, m, u, e)
		}}
	}
}

// painted makes a small picture from what f says about each point, four times finer than it is.
func painted(w, h int, f func(x, y float64) (r, g, b, a float64)) *sprite {
	const fine = 4
	s := &sprite{w, h, make([]uint32, w*h)}
	for y := 1; y < h-1; y++ {
		for x := 1; x < w-1; x++ {
			var c [4]float64
			for i := 0; i < fine*fine; i++ {
				r, g, b, a := f((float64(x)+(float64(i%fine)+.5)/fine)/float64(w)*2-1, (float64(y)+(float64(i/fine)+.5)/fine)/float64(h)*2-1)
				a = math.Max(0, math.Min(1, a))
				c[0], c[1], c[2], c[3] = c[0]+r*a, c[1]+g*a, c[2]+b*a, c[3]+a
			}
			v := uint32(0)
			for i, sh := range [4]int{16, 8, 0, 24} {
				q := c[i] / (fine * fine)
				if i == 3 {
					q *= 255
				}
				v |= uint32(math.Max(0, math.Min(255, q+.5))) << sh
			}
			s.pix[y*w+x] = v
		}
	}
	return s
}

func airPictures() map[string]*sprite {
	round := func(size int, r, g, b, power float64) *sprite {
		return painted(size, size, func(x, y float64) (float64, float64, float64, float64) {
			return r, g, b, math.Pow(math.Max(0, 1-math.Hypot(x, y)), power)
		})
	}
	cloud := func(light, dark [3]float64) *sprite { // balls of wool in the light from above
		return painted(300, 170, func(x, y float64) (float64, float64, float64, float64) {
			x, y = x*150, y*85
			top, l, in := -1e9, 0.0, 0.0
			for _, c := range [][3]float64{{-88, 26, 48}, {-38, -8, 62}, {30, -20, 60}, {88, 20, 50}, {-6, 34, 46}, {46, 36, 42}} {
				dx, dy := x-c[0], y-c[1]
				if d := c[2]*c[2] - dx*dx - dy*dy; d > 0 {
					if z := math.Sqrt(d) + c[1]*.3; z > top {
						top, l, in = z, .5-.5*(dy*.95+dx*.25)/c[2], 1
					}
				}
			}
			l = math.Max(0, math.Min(1, l*.8+.3-y/400))
			return dark[0] + (light[0]-dark[0])*l, dark[1] + (light[1]-dark[1])*l, dark[2] + (light[2]-dark[2])*l, in
		})
	}
	leaf := func(r, g, b float64) *sprite {
		return painted(64, 40, func(x, y float64) (float64, float64, float64, float64) {
			in, k := 0.0, 1-.16*y
			if math.Abs(y) < .86*(1-x*x) || math.Abs(y) < .09 && x < -.6 {
				in = 1
			}
			if math.Abs(y) < .07 {
				k = .72
			}
			return r * k, g * k, b * k, in
		})
	}
	bolt := [][2]float64{{.25, -1}, {-.8, .12}, {-.12, .1}, {-.45, 1}, {.8, -.24}, {.1, -.2}, {.62, -1}}
	return map[string]*sprite{
		"cloud": cloud([3]float64{252, 254, 255}, [3]float64{150, 188, 200}),
		"dark":  cloud([3]float64{150, 164, 184}, [3]float64{58, 70, 94}),
		"soft":  round(96, 255, 255, 255, 1.6),
		"warm":  round(96, 255, 186, 84, 1.6),
		"cool":  round(96, 150, 214, 255, 1.6),
		"sun": painted(200, 200, func(x, y float64) (float64, float64, float64, float64) {
			d, l := math.Hypot(x, y), math.Hypot(x+.25, y+.3)
			if d < .56 {
				return 255, 232 - 62*math.Min(1, l), 128 - 92*math.Min(1, l), 1
			}
			return 255, 214, 96, .6 * math.Pow(math.Max(0, 1-(d-.56)/.44), 2)
		}),
		"beam": painted(36, 84, func(x, y float64) (float64, float64, float64, float64) { // round at both ends, thinner outside
			y *= 84. / 36
			w, end := .62-.12*y, 1.7
			d := math.Hypot(x, math.Max(0, math.Abs(y)-end))
			return 255, 214, 92, (w - d) * 14
		}),
		"ray": painted(120, 256, func(x, y float64) (float64, float64, float64, float64) { // light that falls through the air
			w := .3 + .3*(y+1)
			return 255, 232, 160, math.Pow(math.Max(0, 1-math.Abs(x)/w), 1.3) * math.Min(1, (1-y)*.9) * math.Min(1, (y+1)*6)
		}),
		"line": painted(10, 84, func(x, y float64) (float64, float64, float64, float64) {
			return 178, 226, 255, math.Min(1, (1-math.Abs(x)*1.25)*3) * (y + 1) / 2 * math.Min(1, (1-y)*12)
		}),
		"ring": painted(96, 36, func(x, y float64) (float64, float64, float64, float64) {
			return 200, 236, 255, 1 - math.Abs(math.Hypot(x, y)-.78)*6
		}),
		"bolt": painted(110, 210, func(x, y float64) (float64, float64, float64, float64) {
			in := 0.0
			for i, p := range bolt {
				q := bolt[(i+1)%len(bolt)]
				if (p[1] > y) != (q[1] > y) && x*1.05 < (q[0]-p[0])*(y-p[1])/(q[1]-p[1])+p[0] {
					in = 1 - in
				}
			}
			return 255, 236 - 26*y, 130 - 50*y, in
		}),
		"gust": painted(300, 90, func(x, y float64) (float64, float64, float64, float64) { // a line that rolls up at its end
			x, y = x*150, y*45
			d := 1e9
			if x < 88 {
				d = math.Abs(y - 26)
			}
			if a := math.Atan2(y-2, x-88); a < math.Pi/2 && a > -math.Pi { // round and into itself
				r := 24 - 13*(math.Pi/2-a)/(1.5*math.Pi)
				d = math.Min(d, math.Abs(math.Hypot(x-88, y-2)-r))
			}
			return 226, 248, 250, (4.4 - d) * .8 * math.Min(1, math.Max(0, (x+146)/150))
		}),
		"wave": painted(48, 170, func(x, y float64) (float64, float64, float64, float64) {
			return 255, 196, 120, (1 - math.Abs(x*24-9*math.Sin(y*5.2))/4.6) * 1.6 * math.Pow(math.Max(0, 1-y*y), .8)
		}),
		"bank": painted(380, 60, func(x, y float64) (float64, float64, float64, float64) { // snow that lies somewhere
			top := .72*math.Sqrt(math.Max(0, 1-x*x)) * (.86 + .1*math.Sin(x*7+.6) + .06*math.Sin(x*15))
			l := math.Max(0, math.Min(1, (y+top)/1.1))
			in := 0.0
			if y < 0 && -y < top || y >= 0 && y < .7*math.Sqrt(math.Max(0, 1-x*x)) {
				in = 1
			}
			return 255 - 82*l, 255 - 44*l, 255 - 26*l, in
		}),
		"ice": painted(34, 150, func(x, y float64) (float64, float64, float64, float64) {
			w := .82 * math.Pow(math.Max(0, (1-y)/2), .75) * (1 + .1*math.Sin(y*9))
			l := math.Max(0, 1-math.Abs(x+w*.35)*2.6)
			return 150 + 105*l, 214 + 41*l, 246 + 9*l, (w - math.Abs(x)) * 9
		}),
		"leaf": leaf(126, 196, 92), "gold": leaf(240, 164, 70),
	}
}

func addAir(add func(*sprite, bool)) {
	names := []string{}
	airS = airPictures()
	for n := range airS {
		names = append(names, n)
	}
	slices.Sort(names)
	for _, n := range names {
		add(airS[n], false)
	}
}

// chance is a number from 0 to 1 that is always the same for i and j.
func chance(i, j float64) float64 { return frac(math.Abs(math.Sin(i*12.9898+j*78.233+1.7)) * 43758.5453) }

func (s *show) weather(front bool) {
	if front == false {
		if d := s.t - air.drawn; !air.fresh || s.sc.name != "idle" { // touched, or something else began: it blows over
			air.k = math.Max(0, air.k-.06)
			air.u += math.Max(0, math.Min(.05, d))
		}
		air.drawn, air.fresh = s.t, false
	}
	k, u := air.k, air.u
	if k <= .01 {
		return
	}
	put := func(n string, x, y, sx, sy, rot, al float64) {
		if p := airS[n]; p != nil {
			s.c.part(p, place{float64(p.w) / 2, float64(p.h) / 2, s.in[0] + x, s.in[1] + y, sx, sy, rot, math.Min(1, al) * k}, warp{zoom: 1, sx: 1, sy: 1})
		}
	}
	clouds := func(n string, al float64) { // they come from both sides
		in := 1 - ease(u/.7)
		for i, c := range [][3]float64{{-205, -520, .92}, {212, -512, .86}, {4, -556, 1.16}} {
			d := []float64{-1, 1, 0}[i]
			put(n, c[0]+d*170*in+7*wave(u, .9+.2*float64(i)), c[1]-70*in*(1-math.Abs(d))+4*wave(u+float64(i), 1.7), c[2], c[2], 0, al)
		}
	}
	rain := func(n int, slant, fast float64) {
		for i := range n {
			f := float64(i)
			if (i%3 == 0) != front {
				continue
			}
			c := u*fast*(.85+.3*chance(f, 1)) + chance(f, 2)
			j, v := math.Floor(c), frac(c)
			if u < .35+.5*chance(f, 3) {
				continue
			}
			x, deep := (chance(f, j)-.5)*620, -26+20*chance(f, j+.5)
			if front {
				deep = 14 + 46*chance(f, j+.5)
			}
			if g := v / .78; g < 1 {
				y := -470 + (deep+430)*g
				put("line", x-slant*(1-g)*470, y, .8, .9, math.Atan(slant), .85*math.Min(1, g*8))
			} else {
				g = (v - .78) / .22
				put("ring", x, deep+4, .12+.5*g, .12+.4*g, 0, .8*(1-g))
			}
		}
	}
	switch air.kind {
	case "rain":
		if !front {
			put("soft", 0, 12, 6.6, .55, 0, .12)
			clouds("cloud", 1)
		}
		rain(72, 0, 1.5)
	case "storm":
		if !front {
			for i, b := range [][4]float64{{.12, -232, 1.12, 0}, {2.35, 238, .92, 0}} { // twice, and never quicker: a flash is not nice for everybody
				if v := u - b[0]; v > 0 && v < .7 {
					al := 1 - ease((v-.3)/.4)
					put("soft", b[1]*.6, -420, 10, 8, 0, .3*al*ease(v/.1))
					put("warm", b[1], -345, 4, 4.6, 0, .7*al)
					put("bolt", b[1], -345+10*(1-ease(v/.12)), b[2]*float64(1-2*i), b[2]*ease(v/.08), 0, al)
				}
			}
			clouds("dark", 1)
		}
		rain(84, .22, 1.9)
	case "snow":
		if !front {
			put("cool", 0, -250, 7.4, 6.4, 0, .16)
			clouds("cloud", .96)
			put("bank", 0, 16-8*ease(u/3), 1.72, .9*ease((u-.4)/3.4), 0, 1) // it stays on the ground
		} else {
			put("bank", -215, 42-8*ease((u-1)/3), .72, .8*ease((u-1)/3), 0, 1)
			put("bank", 225, 46-8*ease((u-1.4)/3), .66, .7*ease((u-1.4)/3), 0, 1)
		}
		for i := range 40 {
			f := float64(i)
			if (i%3 == 0) != front {
				continue
			}
			c := u*(.24+.14*chance(f, 1)) + chance(f, 2)
			j, v := math.Floor(c), frac(c)
			if j < 1 && u < .3 {
				continue
			}
			x, y := (chance(f, j)-.5)*640+26*wave(u+f, 1.6), -480+(500+30*chance(f, 5))*v
			al := math.Min(1, v*9) * math.Min(1, (1-v)*9) * ease((u-.2)/.6)
			if i%4 == 1 { // small and far away
				put("soft", x, y, .14, .14, 0, al)
			} else {
				q := .28 + .38*chance(f, 6)
				p := s.a.flake
				s.c.part(p, place{float64(p.w) / 2, float64(p.h) / 2, s.in[0] + x, s.in[1] + y, q, q, u*(chance(f, 7)-.5)*2 + f, al * k}, warp{zoom: 1, sx: 1, sy: 1})
			}
		}
	case "wind":
		if !front {
			for i, c := range [][3]float64{{-540, .72, 330}, {-250, .5, 260}} {
				x := c[0] + c[2]*u*.75
				put("cloud", x, -530+46*float64(i), c[1], c[1]*.9, .03*wave(u, 3), .9*math.Min(1, (380-math.Abs(x))/90))
			}
		}
		for i := range 9 {
			f := float64(i)
			if (i%3 == 0) != front {
				continue
			}
			c := u/(1.15+.5*chance(f, 1)) + chance(f, 2)
			j, v := math.Floor(c), frac(c)
			q := .55 + .55*chance(f, j+3)
			put("gust", -430+860*v, -40-410*frac(chance(f, j)+f*.37), q*(.6+.5*math.Sin(v*math.Pi)), q, 0, .85*math.Sin(v*math.Pi))
		}
		for i := range 13 {
			f := float64(i)
			if (i%2 == 0) != front {
				continue
			}
			c := u/(1.5+.8*chance(f, 11)) + chance(f, 12)
			j, v := math.Floor(c), frac(c)
			y := -30 - 380*chance(f, j+13) + 34*wave(v, 9+4*chance(f, 14))
			q := .55 + .4*chance(f, 15)
			put([]string{"leaf", "gold"}[i/2%2], -430+860*v, y, q, q*(.3+.7*math.Abs(math.Cos(u*5+f))), u*4+f, math.Min(1, math.Sin(v*math.Pi)*4))
		}
	case "sun", "hot":
		hot := air.kind == "hot"
		x, y, q, up := 172.0, -512.0, .9, ease(u/.9)
		if hot {
			x, y, q = 164, -508, 1.1
			q += .03 * wave(u, 5)
		}
		y += 120 * (1 - up)
		if !front {
			put("warm", x, y, 7*q, 7*q, 0, .5*up)
			for i := range 10 {
				a := float64(i)*math.Pi/5 + u*.35
				r := (128 + 7*wave(u+float64(i%2)*.8, 4)) * q
				put("beam", x+math.Sin(a)*r, y-math.Cos(a)*r, .62*q, .5*q, a, .95*up)
			}
			put("sun", x, y, q, q, 0, up)
			if hot {
				put("warm", 0, 6, 7, 1.1, 0, .55*up)
			} else { // a cloud makes room for it
				c := ease((u - .5) / 2.6)
				put("cloud", 150-430*c, -480-20*c, .8, .8, 0, 1-ease((u-2.6)/.9))
			}
		}
		if hot {
			for i := range 8 { // the air trembles
				f := float64(i)
				if (i%2 == 0) != front {
					continue
				}
				c := u*(.42+.12*chance(f, 1)) + chance(f, 2)
				v := frac(c)
				put("wave", (f-3.5)*84+12*wave(u, 2+f*.1), 10-250*v, .9+.2*wave(u, 5+f), 1, 0, .75*math.Sin(v*math.Pi)*up)
			}
			return
		}
		if front { // light on its face, and dust that glows in it
			for i := range 3 {
				a := .5 + .22*float64(i) + .05*wave(u, .9+.2*float64(i))
				put("ray", x-math.Sin(a)*300, y+math.Cos(a)*300, 1.1, 1.9, a, (.2+.06*wave(u, 1.3+float64(i)))*up)
			}
		}
		for i := range 14 {
			f := float64(i)
			if (i%2 == 0) != front {
				continue
			}
			c := u*(.3+.15*chance(f, 1)) + chance(f, 2)
			j, v := math.Floor(c), frac(c)
			q, p := (.3+.35*chance(f, 5))*(.7+.3*wave(u, 6+f)), s.a.star
			s.c.part(p, place{32, 32, s.in[0] + (chance(f, j)-.5)*600 + 14*wave(u+f, 1.4), s.in[1] - 60 - 330*chance(f, j+9) - 60*v, q, q, 0, math.Sin(v*math.Pi) * up * k}, warp{zoom: 1, sx: 1, sy: 1})
		}
	case "cold":
		if !front {
			put("cool", 0, -230, 7.6, 6.6, 0, .3)
			put("cool", 0, 10, 7.2, 1, 0, .8*ease(u/1.5))
			put("bank", 0, 14-5*ease(u/2), 1.66, .5*ease((u-.3)/2), 0, 1)
		}
		if !front { // icicles grow from the snow above
			in := ease(u / .7)
			for i := range 11 {
				f := float64(i)
				q := (.5 + .6*chance(f, 4)) * ease((u-.4-.12*frac(f*.37)*4)/1.4)
				put("ice", (f-5)*55+10*(chance(f, 6)-.5), -524-60*(1-in)+75*q, .8*(.7+.3*q), q, 0, .95)
			}
			put("bank", 0, -540-60*(1-in), 1.62, 1, 0, 1)
		}
		for i := range 9 { // frost in the air
			f := float64(i)
			if (i%4 == 0) != front {
				continue
			}
			side := float64(i%2*2 - 1)
			q := (.34 + .5*chance(f, 2)) * ease((u-.15*f)/.6) * (.94 + .06*wave(u+f, 5))
			p := s.a.flake
			s.c.part(p, place{float64(p.w) / 2, float64(p.h) / 2, s.in[0] + side*(212+80*chance(f, 1)), s.in[1] - 30 - 50*f + 8*wave(u+f, 1.3), q, q, f + .25*wave(u+f, .9), .95 * k}, warp{zoom: 1, sx: 1, sy: 1})
		}
		for i := range 14 { // fine ice in the wind
			f := float64(i)
			if (i%3 == 0) != front {
				continue
			}
			c := u*(.4+.2*chance(f, 21)) + chance(f, 22)
			j, v := math.Floor(c), frac(c)
			put("soft", 330-660*v, -450*chance(f, j+23)+70*v, .13, .13, 0, .9*math.Sin(v*math.Pi))
		}
		if front { // its breath
			for i := range 4 {
				if v := (u - .7 - 1.15*float64(i)) / 1.3; v > 0 && v < 1 {
					for n := range 3 {
						d := float64(n)
						put("soft", 40+110*v+34*d*v, -150-60*v-18*wave(d+v*2, 2), (.5+1.1*v)*(1-.16*d), (.42+.9*v)*(1-.16*d), 0, .95*math.Sin(math.Pi*math.Sqrt(v)))
					}
				}
			}
		}
	}
}
