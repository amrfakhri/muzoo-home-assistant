'use strict';
// "Hop Hop Hop", the whole song: 101.746 beats a minute, the first beat after .55 s. Everything here is written in beats: the voice keeps to half beats, seen in a picture of the sound. Only the goodbye at the end is spoken freely.
(()=>{const start=.55,bpm=101.746,s=b=>Math.round((start+b*60/bpm)*1000)/1000,line=(a,l)=>l.split(/ (?=[\d.]+ )/).map((w,i)=>i?[s(parseFloat(w)),w.replace(/^[\d.]+ /,'')]:[s(a),w]);
(window.Songs??={}).hop={name:'Hop Hop Hop',file:'kids/hop.mp3',bpm,start,long:138.2,end:137.6,hero:'bunny',
lines:[
 [16,'Hop, 16.5 hop, 17 hop, 17.5 come 18 count 18.5 with 19 me!'],
 [20,"Beeno's 21 hopping, 22 one, 22.5 two, 23 three!"],
 [24,'Four 24.5 and 25 five, 25.5 now 26 touch 26.5 the 27 sky,'],
 [28,'Clap 28.5 your 29 hands 29.5 and 30 wave 30.5 them 31 high!'],
 [48,'One 48.5 little 49 carrot, 50 crunch, 50.5 crunch, 51 crunch!'],
 [52,'Two 52.5 red 53 apples 54 for 54.5 our 55 lunch!'],
 [56,'Three 56.5 little 57 ducks 57.5 go 58 splash, 58.5 splash, 59 splash!'],
 [60,'Four 60.5 little 61 frogs 61.5 go 62 dash, 62.5 dash, 63 dash!'],
 [64,'Five 65 little 66 stars 67.5 come 68 out 69 to 70 play,'],
 [71,'We 72 counted 73.5 to 74 five! 76 Hip 77 hip 77.5 hooray!'],
 [128,'Hop, 128.5 hop, 129 hop, 129.5 come 130 count 130.5 with 131 me!'],
 [132,'Clap 132.5 your 133 hands 133.5 and 134 wave 134.5 them 135 high!'],
 [144,'Six 144.5 busy 145 bees 145.5 go 146 buzz, 146.5 buzz, 147 buzz!'],
 [148,'Seven 148.5 baby 149 chicks 149.5 all 150 soft 150.5 with 151 fuzz!'],
 [152,'Eight 152.5 little 153 fish 153.5 go 154 swish, 154.5 swish, 155 swish!'],
 [156,'Nine 156.5 bright 157 candles, 158 make 158.5 a 159 wish!'],
 [160,'Ten 161 little 162 lanterns, 164 glowing 166 bright,'],
 [167,'We 168 counted 169.5 to 170 ten!'],
 [172,'What 172.5 a 173 happy 174 night! 175 Yay!'],
 [180,'Hop, 180.5 hop, 181 hop, 181.5 you 182 count 182.5 with 183 me!'],
 [184,"Beeno's 185 hopping, 186 one, 186.5 two, 187 three!"],
 [188.5,'One 188.75 to 189 ten, 189.5 we 190 touched 190.5 the 191 sky,'],
 [192,'Clap 192.5 your 193 hands 193.5 and 194 wave 194.5 goodbye!'],
 [218.2,'Bye-bye, 219.3 Beeno!'],
 [223.5,'Bye-bye!']].map(l=>line(...l)),
// number, when it is sung, when the child answers
count:[[1,96,100],[2,104,106],[3,112,114],[4,116,118],[5,120,122]].map(([n,a,b])=>[n,s(a),s(b)]),
numbers:[22,22.5,23,24,25].map(s),
parts:[[-1,'intro'],[16,'chorus'],[32,'dance'],[48,'carrot'],[52,'apples'],[56,'ducks'],[60,'frogs'],[64,'stars'],[71,'hooray'],[80,'party'],[95.7,'count'],[128,'short'],[136,'solo'],[144,'bees'],[148,'chicks'],[152,'fish'],[156,'candles'],[160,'lanterns'],[167,'ten'],[180,'last'],[196,'parade'],[216,'bye']].map(([b,n])=>[s(b),n])}})();
