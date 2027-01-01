package main

import (
	"embed"
	"encoding/json"
	"math"
	"runtime/debug"
	"sync"
)

//go:embed art/*.json
var art embed.FS

// The scene is 1280x800 as it is seen; the glass is a portrait panel, so the frame is kept the panel's
// way round: the seen pixel (x, y) is word x*H + (H-1-y).
const (
	W = 1280
	H = 800
)

// sprite is a picture with its colour already multiplied by its cover, 0xAARRGGBB.
type sprite struct {
	w, h int
	pix  []uint32
}

func load(name string) *sprite { panic(name) }

// cut is a part of a sprite with an empty border of one pixel, so its edges stay soft when it turns.
func (s *sprite) cut(x, y, w, h int) *sprite {
	o := &sprite{w + 2, h + 2, make([]uint32, (w+2)*(h+2))}
	for j := 0; j < h; j++ {
		copy(o.pix[(j+1)*o.w+1:(j+1)*o.w+1+w], s.pix[(y+j)*s.w+x:(y+j)*s.w+x+w])
	}
	return o
}

// tint gives a white sprite a colour.
func (s *sprite) tint(c uint32) *sprite {
	o := &sprite{s.w, s.h, make([]uint32, len(s.pix))}
	for i, v := range s.pix {
		o.pix[i] = scale(c|0xff000000, v>>24)
	}
	return o
}

// scale multiplies all four parts of a colour by a/255.
func scale(c, a uint32) uint32 {
	a += a >> 7
	return (c&0xff00ff)*a>>8&0xff00ff | (c>>8&0xff00ff)*a&0xff00ff00
}

// mix is a and b, f of 256 the way from a to b.
func mix(a, b, f uint32) uint32 {
	g := 256 - f
	return ((a&0xff00ff)*g+(b&0xff00ff)*f)>>8&0xff00ff | ((a>>8&0xff00ff)*g+(b>>8&0xff00ff)*f)&0xff00ff00
}

// warp is where Zuzu's body stands and how it is squashed, bent and turned. Points before it are screen
// pixels from the middle of the feet.
type warp struct{ x, y, zoom, sx, sy, rot, bend float64 }

const tall = 330.0 // the height the bend is counted over

// place is where a part goes before the body's own movement.
type place struct {
	ax, ay float64 // the point of the picture that is put
	x, y   float64 // here
	sx, sy float64
	rot    float64
	alpha  float64
}

type cmd struct {
	s              *sprite
	x0, x1, y0, y1 int
	a              uint32
	// the picture's u and v at (x, y): u = u00 + ux*x + (uy + uxy*x)*y + uyy*y*y + uxx*x*x
	u, v quad
	// a plain rectangle when s is nil
	color         uint32
	cx, cy, c, sn float32
	hw, hh        float32
}

type quad struct{ k, x, y, xx, xy, yy float64 }

type canvas struct {
	bg, pix []uint32
	cmds    []cmd
}

func (c *canvas) part(s *sprite, p place, w warp) {
	if p.alpha <= .004 || p.sx == 0 || p.sy == 0 || w.sx <= 0 || w.sy <= 0 {
		return
	}
	cr, sr := math.Cos(p.rot), math.Sin(p.rot)
	cw, sw := math.Cos(w.rot), math.Sin(w.rot)
	x0, y0, x1, y1 := math.Inf(1), math.Inf(1), math.Inf(-1), math.Inf(-1)
	for i := 0; i <= 4; i++ {
		for j := 0; j <= 4; j++ {
			px, py := (float64(s.w*i)/4-p.ax)*p.sx, (float64(s.h*j)/4-p.ay)*p.sy
			x, y := p.x+px*cr-py*sr, p.y+px*sr+py*cr
			h := y / tall
			x, y = x*w.sx+w.bend*h*h, y*w.sy
			x, y = w.x+w.zoom*(x*cw-y*sw), w.y+w.zoom*(x*sw+y*cw)
			x0, x1, y0, y1 = math.Min(x0, x), math.Max(x1, x), math.Min(y0, y), math.Max(y1, y)
		}
	}
	k := cmd{s: s, a: uint32(math.Min(1, p.alpha)*255 + .5)}
	k.x0, k.x1 = int(x0)-3, int(x1)+4
	k.y0, k.y1 = int(y0)-3, int(y1)+4
	if k.x0 >= k.x1 || k.y0 >= k.y1 {
		return
	}
	// back from the screen: X' and Y' before the turn, linear in x and y
	xx, xy := cw/w.zoom, sw/w.zoom
	x00 := -(xx*w.x + xy*w.y)
	yx, yy := -sw/w.zoom, cw/w.zoom
	y00 := -(yx*w.x + yy*w.y)
	yx, yy, y00 = yx/w.sy, yy/w.sy, y00/w.sy // before the squash
	b := w.bend / tall / tall
	X := quad{(x00 - b*y00*y00) / w.sx, (xx - 2*b*y00*yx) / w.sx, (xy - 2*b*y00*yy) / w.sx, -b * yx * yx / w.sx, -2 * b * yx * yy / w.sx, -b * yy * yy / w.sx}
	Y := quad{y00, yx, yy, 0, 0, 0}
	lin := func(a, b, d float64) quad {
		return quad{a*X.k + b*Y.k + d, a*X.x + b*Y.x, a*X.y + b*Y.y, a * X.xx, a * X.xy, a * X.yy}
	}
	k.u = lin(cr/p.sx, sr/p.sx, p.ax-(cr*p.x+sr*p.y)/p.sx)
	k.v = lin(-sr/p.sy, cr/p.sy, p.ay-(-sr*p.x+cr*p.y)/p.sy)
	c.cmds = append(c.cmds, k)
}

func (c *canvas) rect(cx, cy, hw, hh, rot float64, color uint32, alpha float64) {
	if alpha <= 0 {
		return
	}
	r := math.Hypot(hw, hh) + 1.5
	k := cmd{color: color | 0xff000000, a: uint32(math.Min(1, alpha)*255 + .5), cx: float32(cx), cy: float32(cy), c: float32(math.Cos(rot)), sn: float32(math.Sin(rot)), hw: float32(hw), hh: float32(hh)}
	k.x0, k.x1, k.y0, k.y1 = max(0, int(cx-r)), min(W, int(cx+r)+1), max(0, int(cy-r)), min(H, int(cy+r)+1)
	if k.x0 < k.x1 && k.y0 < k.y1 {
		c.cmds = append(c.cmds, k)
	}
}

type partInfo struct {
	X, Y  float64
	W, H  int
	Pivot [2]float64
	Angle float64
}

type fontInfo struct {
	Size, Base, Pad float64
	H               int
	Glyphs          map[string][3]float64
}

type info struct {
	Parts map[string]partInfo
	Rest  map[string]float64
	Floor [2]float64
	One   float64
	K     float64
	Coin  struct{ W, N int }
	Fonts map[string]fontInfo
}

type font struct {
	fontInfo
	glyph map[rune]*sprite
}

type assets struct {
	info
	pic    map[string]*sprite
	coin   []*sprite
	digit  map[rune]*sprite
	fonts  map[string]*font
	shade  *sprite
	star   *sprite
	drop   *sprite
	brow   *sprite
	heart  *sprite
	mat    *sprite
	flake  *sprite
	mode   string  // the mood at home
	worn   *sprite // for it
	wornAt [2]float64
	suit   string // the clothes of a season, and what stands beside Zuzu
	cap    *sprite
	bow    *sprite
	beside []*sprite
	held   *sprite   // the umbrella, in the right hand
	cake   []*sprite // with its candles this way and that
	at     map[string][4]float64
	mood   []uint32 // the room in the colour of the feeling, and a copy to fade through
	mixed  []uint32
	cloud  *sprite
	mouth  []float64
	sound  []byte
	prop   []*sprite
	keep   bool
	now    string // the scene mouth, sound and prop are for
	bg     []uint32
}

func loadAssets() *assets {
	a := &assets{pic: map[string]*sprite{}, digit: map[rune]*sprite{}, fonts: map[string]*font{}}
	b, _ := art.ReadFile("art/parts.json")
	if err := json.Unmarshal(b, &a.info); err != nil {
		panic(err)
	}
	for n := range a.Parts {
		a.pic[n] = load(n)
	}
	c := load("coin")
	for i := 0; i < a.Coin.N; i++ {
		a.coin = append(a.coin, c.cut(i*a.Coin.W, 0, a.Coin.W, a.Coin.W))
	}
	for _, d := range "0123456789" {
		a.digit[d] = load("d" + string(d))
	}
	a.digit[':'] = load("dc")
	for n, col := range map[string]uint32{"big": 0xfff6ee, "small": 0xffd9c4} {
		f := &font{a.info.Fonts[n], map[rune]*sprite{}}
		sheet := load("font_" + n)
		for g, m := range f.Glyphs {
			for _, r := range g {
				f.glyph[r] = sheet.cut(int(m[0]), 0, int(m[1]), f.H).tint(col)
			}
		}
		a.fonts[n] = f
	}
	soft := func(w, h int, f func(x, y float64) float64, col uint32) *sprite {
		s := &sprite{w, h, make([]uint32, w*h)}
		for y := 1; y < h-1; y++ {
			for x := 1; x < w-1; x++ {
				v := f((float64(x)+.5)/float64(w)*2-1, (float64(y)+.5)/float64(h)*2-1)
				s.pix[y*w+x] = scale(col|0xff000000, uint32(math.Max(0, math.Min(1, v))*255))
			}
		}
		return s
	}
	a.shade = soft(200, 40, func(x, y float64) float64 { return .5 * (1 - math.Hypot(x, y)) }, 0x021a1c)
	a.star = soft(64, 64, func(x, y float64) float64 {
		x, y = math.Abs(x), math.Abs(y)
		d := math.Sqrt(x) + math.Sqrt(y) // a star with four points
		return (1 - d) * 5
	}, 0xfff3c0)
	a.brow = soft(84, 30, func(x, y float64) float64 {
		x *= 42
		y *= 15
		return 8.5 - math.Hypot(math.Max(0, math.Abs(x)-30), y)
	}, 0x1b2f86)
	a.heart = soft(64, 60, func(x, y float64) float64 { // two circles and a point
		x, y = math.Abs(x), y+.08
		if y < -.3 || x*.9 > .9-(y+.3)*.95 && y < .1 {
			return (.47 - math.Hypot(x-.44, y+.38)) * 22
		}
		return math.Max((.47-math.Hypot(x-.44, y+.38))*22, (.93-x-(y+.02)*1.02)*16)
	}, 0xff5f6d)
	a.flake = soft(56, 56, func(x, y float64) float64 {
		r, v := math.Hypot(x, y), 0.0
		for i := 0; i < 3; i++ {
			c, s := math.Cos(float64(i)*math.Pi/3), math.Sin(float64(i)*math.Pi/3)
			v = math.Max(v, 1-math.Abs(x*s-y*c)*9)
			for _, k := range [2]float64{1, -1} { // small arms
				u, w := (x*c+y*s)*k, math.Abs(x*s-y*c)
				v = math.Max(v, 1-math.Abs(u-.5-w)*8-math.Max(0, w-.22)*20)
			}
		}
		return v * 1.6 * math.Min(1, (.95-r)*8)
	}, 0xe6f8ff)
	a.drop = soft(60, 80, func(x, y float64) float64 {
		w := .8
		if y < .25 {
			w = .8 * math.Sqrt(math.Max(0, (y+1)/1.25))
		} else {
			w = .8 * math.Sqrt(math.Max(0, 1-(y-.25)*(y-.25)/.55))
		}
		return (w - math.Abs(x)) * 12
	}, 0x8fd9ff)
	a.cloud = soft(200, 100, func(x, y float64) float64 {
		v := 0.0
		for _, c := range [][3]float64{{-.5, .3, .42}, {-.1, -.05, .6}, {.38, .15, .5}, {.05, .4, .5}} {
			v = math.Max(v, 1-math.Hypot(x-c[0], (y-c[1])*.62)/c[2])
		}
		return v * 3.2 * math.Min(1, math.Max(0, (.86-y)*3))
	}, 0xd8f3ee)

	// the room: the home screen's small picture made large, with a grain too fine to see so it has no steps
	g := load("bg")
	a.bg = make([]uint32, W*H)
	bayer := [4][4]float64{{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}}
	for x := 0; x < W; x++ {
		fx := math.Max(0, math.Min(float64(g.w-1)-.001, (float64(x)+.5)*float64(g.w)/W-.5))
		for y := 0; y < H; y++ {
			fy := math.Max(0, math.Min(float64(g.h-1)-.001, (float64(y)+.5)*float64(g.h)/H-.5))
			i, tx, ty := int(fy)*g.w+int(fx), fx-math.Floor(fx), fy-math.Floor(fy)
			v := uint32(0xff000000)
			for sh := 0; sh < 24; sh += 8 {
				p := func(j int) float64 { return float64(g.pix[j] >> sh & 255) }
				c := (p(i)*(1-tx)+p(i+1)*tx)*(1-ty) + (p(i+g.w)*(1-tx)+p(i+g.w+1)*tx)*ty
				v |= uint32(c+(bayer[y&3][x&3]+.5)/16) << sh
			}
			a.bg[x*H+H-1-y] = v
		}
	}
	return a
}

// pill is a button's shape, a little lighter at the top.
func pill(w, h int, col uint32) *sprite {
	s := &sprite{w + 2, h + 2, make([]uint32, (w+2)*(h+2))}
	r := float64(h) / 2
	for y := 1; y <= h; y++ {
		for x := 1; x <= w; x++ {
			px, py := float64(x)-.5, float64(y)-.5-r
			d := math.Hypot(math.Max(0, math.Max(r-px, px-float64(w)+r)), py)
			v := math.Max(0, math.Min(1, r-d+.5))
			c := mix(col|0xff000000, 0xffffffff, uint32(34*(1-float64(y)/float64(h))))
			s.pix[y*s.w+x] = scale(c, uint32(v*255))
		}
	}
	return s
}

// outfits are the clothes of a season: the cap, the bow tie, and what stands beside Zuzu.
var outfits = map[string][]string{"": {"", ""}, "ramadan": {"cap_ramadan", "", "lamp1", "lamp2"}, "eid": {"cap_eid", "bow", "balloons"}, "adha": {"cap_eid", "bow", "sheep"}, "trip": {"cap_trip", "", "suitcase"}, "rain": {"", ""}, "birthday": {"cap_party", "bow", "balloons"}}

// ready loads what one scene needs and lets go of the last one's.
func (a *assets) ready(name string) {
	if a.now == name {
		return
	}
	a.now, a.prop, a.mouth, a.sound, a.mat = name, nil, nil, nil, nil
	debug.FreeOSMemory() // the last scene goes before the next one comes
	defer debug.FreeOSMemory()
	b, _ := art.ReadFile("art/" + name + ".json")
	json.Unmarshal(b, &a.mouth)
	b, _ = art.ReadFile("art/" + name + ".snd")
	a.sound = unpack(b)
	if a.keep { // an answer stays in the room of its question
		if a.mood != nil {
			a.now = ""
		}
	} else {
		a.feel(scenes[name].tint)
	}
	if name == "sale" || scenes[name].tap {
		return
	}
	var p struct{ W, N int }
	b, _ = art.ReadFile("art/props.json")
	json.Unmarshal(b, &p)
	if n := map[string]string{"suhoor": "night", "pray": "prayer"}[name]; n != "" {
		name = n
	}
	if a.now == "pray" {
		a.mat = load("mat")
	}
	g := load("p_" + name)
	for i := 0; i < p.N; i++ {
		a.prop = append(a.prop, g.cut(i*p.W, 0, p.W, p.W))
	}
}

// feel makes the room in the colour of a feeling.
func (a *assets) feel(tint [3]float64) {
	if tint == [3]float64{} {
		a.mood, a.mixed = nil, nil
		return
	}
	if a.mood == nil {
		a.mood = make([]uint32, W*H)
	}
	a.each(func(i int) {
		v := a.bg[i]
		l := (.3*float64(v>>16&255) + .6*float64(v>>8&255) + .1*float64(v&255)) * 1.15
		ch := func(k float64) uint32 { return uint32(math.Min(255, l*k+.5)) }
		a.mood[i] = 0xff000000 | ch(tint[0])<<16 | ch(tint[1])<<8 | ch(tint[2])
	})
}

// each goes over the room with every core.
func (a *assets) each(f func(i int)) {
	var wg sync.WaitGroup
	const n = W * H / 8
	for w := 0; w < 8; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := w * n; i < (w+1)*n; i++ {
				f(i)
			}
		}()
	}
	wg.Wait()
}

// room is the background with this much of the feeling in it.
func (a *assets) room(k float64) []uint32 {
	m := uint32(k*64 + .5)
	switch {
	case a.mood == nil || m == 0:
		return a.bg
	case m >= 64:
		return a.mood
	}
	if a.mixed == nil {
		a.mixed = make([]uint32, W*H)
	}
	a.each(func(i int) {
		x, y := a.bg[i], a.mood[i]
		rb := ((x&0xff00ff)*(64-m) + (y&0xff00ff)*m) >> 6 & 0xff00ff
		g := ((x&0xff00)*(64-m) + (y&0xff00)*m) >> 6 & 0xff00
		a.mixed[i] = 0xff000000 | rb | g
	})
	return a.mixed
}
