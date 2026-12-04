#!/usr/bin/env python3
"""FIRST NOTE — Badge Presentation Sprint (stdlib-only renderer).

Renders the entrant's Detail Passport card as a single 1024x1024 PNG:
a gold FIRST NOTE stamp, the name, the Prelude Pass number and the
personal eight-note melody, framed like a profile page section.

The program is fully deterministic (no network, no clock, no random
numbers) and writes /output/entry.png, or $MAKEFUN_OUTPUT_DIR/entry.png
when that variable is set.

Stdlib only, on purpose: the grader runs `python3 -P -s /bot/main.py`
in a stock python:3.13 image, which ships NEITHER Pillow NOR any font
files — the previous version died there with ModuleNotFoundError on
its Pillow import (exit code 1) even though it ran fine locally.
So this file carries its own rasterizer (rectangles, thick lines,
ellipses, polygon fill) and its own text engine: glyph outlines baked
from the DejaVu fonts (free, Bitstream Vera license) as compressed data
below, rasterized with 4x supersampling for smooth edges. Layout,
strings, sizes, colours and section order are unchanged from the
Pillow version, so the card looks the same.

Structure: a palette + baked glyph data up top, a small Canvas with
scanline polygon fill in the middle, text helpers, and a PassportCard
class that paints the card one section at a time — frame, header,
profile row, seal, melody staff, footer — in that fixed order.
"""

import ast
import base64
import math
import os
import struct
import zlib

SIDE = 1024
SS = 4  # text supersampling factor (antialiasing)

PALETTE = {
    "navy": (12, 27, 46),
    "panel": (18, 38, 63),
    "panel_line": (38, 66, 100),
    "gold": (212, 175, 55),
    "gold_bright": (232, 199, 102),
    "gold_dim": (160, 128, 54),
    "white": (245, 241, 230),
    "muted": (143, 163, 184),
    "ink": (10, 20, 34),
}

MELODY = (("C", 0), ("E", 2), ("G", 4), ("A", 5),
          ("G", 4), ("E", 2), ("D", 1), ("C", 0))

# Baked DejaVu glyph outlines: {"bold"|"serif": {"upm", "ascent",
# "descent", "glyphs": {char: {"adv", "lsb", "c": [[[x, y], ...], ...]}}}}
# Coordinates are font units, y-up, baseline 0. zlib + base85 packed.
_GLYPH_BLOB = "c-rlK&CYGdaowwE_9cK1(EmS~5wht7R7^pl287`OZ83IY*%U-G0AXmByh4z?LS7*AJW8G<r`K9l)#qMbQD$sFgK%)U`#b0C-MhQGepglf<J(_;^{ZdL{hJ^C<J&jC{=4V@OKR(ne)RUm*MIfp-~YpNoOjC4@h`u$KRnv1&p-V2ufF~D-+YZ9{v7{)@yq{wzTReke)_Ag|B{2}^<O=&{`}AXRW9W@%B_um{YO8tQLYK2JjNMyewGtPb77PkMth#oUgu{eR}9KNgVN7n&3Xp4VUY1j-Dfay^U^W~6<=$3?o1`VHgp5bVc?;q77Pl$R`^Lu7~lqdVUY2)KJc}Kx%Gzk+Z^Dbd0_?}cgq70?HPlPS@+bjCj11?c|Pb2+Q!{d<KWCKt<J%D)6^$_bH0{1>t6C1WKOg_@3uET=+D{g#hH!gFZS$wnfAOMi*I?pGZJ6_{JmGM%ab~Gn_RH-_iH7$7XPgGlWe#}&+D}o_wM<f=QeRy>ltXn(|o?fs@(5<=Do58{rSAfy??Ie^EY!g5zzCEX4@RJ=gLj4RW9fGgDaoQd8xq{$>l88;6CP>pEu~7+H>%HPH!5N=gU7gLxbn7Ti@|X-5TWQb86#rYI;7WY|UUj?^c>7I?f<z2JKLSO(&BU`Ev8DEPwwbf#*E6P-nME63_iV`^&}L=eM}3&j~(Af@?lk=uz<Zb!PM^lT@G2HR*gL|9fBiT$3#FJoh1q9rAzR&-Lsw&s#l2LE<WB`$!V`+)roqTs9tnavoX7<PXm^PgWhzM^;j0tIx+2Zb3gcFH<M!ESae9+^2LN#C;aIlj6?4l+HtaD7tVu^Bl=S!dmA*={~FAp8R`1-<hJ;edfUBJKRN^xbd=lmyMmyofN&!B5W@GbPCvq1S{!epZiyys@*{{{7!$)zj3Q}f4*01{LZ0@#`)m>jU=|yp-Qrvb?Bh;x$C@R=XqI&>vW#TbxwKLyPrAt(YPkhckEo-IY9PW!|6w$ANm_bEb1H@p5}J;fAE~O^ZhX}=Zb?xE>dy)xK=n;lRUYcd+LmqvnD#c1zdp~qMSWi71#N!{}SOJcD!`*M{t)6?j<hL!2C$FkT%8%`N{J?{sa<a@Nf-E5FWvW6G--35(ay4itCU)pIQ3(O(knA`|#Dq16?74T3I|Q_=L3DGQ=Gx+8~13CNDmmD|g9>vqZU*CdN7U&%q)~J<>qCKQZf`x&0M4AU!THg3kBZ9d}E7({#4+`P3{%k}#o*vF4_=4%z${fAQO=%>MjEq(k6Sq(9EwO{8P+ygy$t<rvJCkND7o*Y!!pIk(YsPY=;;zm~At_mw`6r*V$|{+i=+>sF{8hx@wPu~s~8%xmzZn?v!N#8b!hE_s1`UPh#sw))HEb5+H%&l{J;V|b*st|4sgTNsG&)_rxo)=%%H?@+$J@3j_pPlG*T)1O;#22>TE^iV(nJ%sL)0<uI7zA2fNq1QAMsGy^|rMV4^hNLLelv*VPahIY~TXAfPPGrUNq`IBE;Y{)_4T{Ti$Wg}1iZ*$WQo26d68res+CA>LT91d#y<#4-_n6|$J!U_2B=BOxq&8TfzJ}#^%F0-&PQk`S?374c-%c@ymG4wF#JZF3l}>m+EbhMkFlqeJkN%urc`jh{?@KY7Yxwob)n9xacCyH*o?P`@lVu#rUF41X=-Se@_7SOzybK~~Rf)56AF{O#w#;qY3(6h;j@6fDln(3KSxb};FQ_&+x}mhGbhPxnj9H~?oAJ?8NlfvpCu^^9!{^HPc-HfPHJ`<kj;c@3ObpEXc}j=BP?j2oH+`yK)tBJ8-_6&?ba*UUF4t;42g8^7xi8t*->4iL^Ri<Y@Sy+O`=HO<evgCBTik<f+9Me5JqU(d#=D~wU%M_xjr-o$-@~vzeR+>|F|1<~*n6y*!U!Y7GV_ckU6tUVNyouil;<kbB7qdi6rrQTIFhYGgNnEAw3N6R9lC3p;=~{nSyxA1Y?5oIeZx&UkK9St)Nm7}pLbc5tFX)_84dnEOoJV+HQ_#;WQ6;RE#SG$qya38;xla`l=BL8C4aZt<E1N?2CGr2L1CGs!D9Ui*98k(`tlW*7LBct7QJ)zze79K_xCZibf4!wPJh6YEhm36bqY=Cx#r8~`rMA@FOi{h>Fu818vfcDI#)BZ>2P{26jc(f;FCJKFYTclU-Lszz8U;PyTsp^g^9aqU-=wuIA<VA;M|NxIBg>zzLBexcv&Ml=~mg+3%Z0zm8)k|jCD2o#)2E=Z!!)(I!+5XKZlYa8>d35pcFo1wTX(M_++D=sm~Ti>6*T&h8ahrEsdz)>SYSqhool#=WNaFX?#=rU#VUsDOCN8sy49V^j4|hEm66a6t7SyOpC`8WE4K<g!PiaOx>}_Sm=dJSfd6mF!fEWOP16j-<130srh1C>43?d4wP!P>=8-QD8^Z&-OU8KWEzapHHQYUV043H5>9RXs4Iw*pQIGO8U4DO=^A)Wmy-iC=%Rbft!ZwUcH?2?8=1C-m#u5YI#dZxEKx1j>Xm&htgSNE+!h(zA)l6ZO6P%_sB_HyE&JMf(H*ElvjM#rU7Z`#d?$_R+=Ke`Dx}McVpEXvV+WBxq&R~9<<7v#cu)buk$F(D!C8_kWR>B6pU2A4_aVh}pPAwT<0y4}Fc`CZfIi6%zk<9e-Chan$v17VXBO?lW$RMc_VuD2!s%7G4Y|S<x(JuPV1wjl!TxZw%AqjrB6yr_@1Ygj_f>)*#=Iz{1__<lH`+S1X+%f;R&4wt(?gg>zv&|ELsdrcM^M^Pz~7BMUWe!0$4*tgj@x;zox?L9JD|{W?C8?a(y1PozZ9?Rya2~tYyyj990aRp%!Pc;){;z!EQuQ-Zp9rEBjeVI$8k@^{u;Th+_$tX$u!B|#7{vp#%e)J#)U~^V$jrg#JfR~#@1)LI6jEjgaN4A<OImxoe3^msLuV_KV2;y`8KQbnNb@%2H&rW!pWH~dzqT-?_)3j?8RQ5^SkFeYj~OFvGW%FnDcO(WkG|Z?~zPsIyLG`Fn^j>Yq?UfjyH1A8wO9ENO!}5EuS~Yl^V&04_>Ag{OB?jJM_=)Tx;t-Be`ZmLte{*51zz*X#i>F&?w|>z%!nFGajC^xmuu0x8~D5{vdx3J05t!WBmG?KL^{F#9}hCf5?xph^Fmeb<Hxuvb$we`*&GJHn5$tT?_lSbG?7JVRC*tFH&1=UOo}%PmOGEPaLedBPijTPr{jL(i1bBZcSVyPkht(6ZILnlAw}ixxSw~1dO1X1cX*(I#Q-~BUcI)#bSPn88M?=seGE7r7;3zpFseb=L33>!amO*9D943C`RyRM8v}wESTDog9B39ys%}q2+foZ$AKx^?Qn6u^RdY-G?NdvnikB1^TjmkbL3|+sc~+QO$;0vB8N>n7SLF_0epncPma&d)O~nwB>T%DykTJ$geSB<<(z|VF_&YxciRnkZ?f!#eatb_S2ILlkBw=?+|OY^I|JLWc60_0p;W#J0taIC2q?(mzm9ZhLxD>?mxK!5$s-S<75iRzAI@MUIQ)ydg*&H7XFjFRfXZ<lm2*vg`6oBOtVbGtFMl`p@XM&k80Oi%2JVGe>z%=e91LaKM(uY7-^2TV^71aJ{~#C24}SV*uPb>;p36s`Z?|$?<GqoVZjn`9gXBJixUw(cuJ?7!>KFH{#;8ANP5NH$mFQi6pMF;QAuq+N`ngk+SLG~1lfNciUX0_-t0dELj<ez_^k|Tu48-9``s0|>g<k6k4+Wn!E4&-sNx#sOIQNO|@&1ePLdEu4{C#)-{yrWV-Dh91KsX8Y+>KbHIW*5Cs%f}5;8KGVPJTDtcZAa;otTdn<9I85l^76draK=hFdmc;s53w3S%vN_@g}53v2~B^iw*lHW&g=y4jYqQhe+fyQ|{O&uJ2c050a&X@zaz;yn05!J1cw+!5|$T_M7Yl#O<o=w;c9cI!56`AdX{>$$^n08ojP4^~BeUfCk&YKMrH&Z94QD29oKAVoZ73T%dz<iWM3Fr;Z4v-l-g_*2^M7sZ}V9@-o(azHjSxD9siW`(tL+iY<7DPyF$VMtx+~cb&-h8L4>DJa25*2#j0Q=U9RA^dEJkQt#h5Z1NSIz^UmTDZ%tJ)9idp5;C2i8>!|Kb85H1RuD61N+fxS4rz6n{{Sy^1&GM&g^S4N7+H`lA2ojpWr0u3S%=>&zZ>=~#dEgBrJy!TMq_SIojAv|pH$Z4jn3JMm$k6Ka~*2fgBzaw%vITlK`0bJKvCu`7JbaS`z}~00NeAvG=#?b%4K)EBaxH@#o-GU9bSc|-Uz86yAOzg?0f_Aph<TG=XsuR15l+qn8$E{96FiNSl61Mor=vtzdNxrDMYYm%@4pJU^Tt~D_A5WNhZeEsM{CgN3<y9b%K}E<MPy1n>-MQTW>ua$f~VqP(L$S#T<4uhzOqyEka)xq6c?VjGPZL=o#iv<<7?RoDbIi9v_sf#>%W7D4?t$R-vJ9?op`e?Q%1>AZc?X!+$M?4}KyR5B_Xt^+=x?W}I*zAUr3?>6}tT)rAQHt$mOB^6?*@BKSQs{^-TjU;P6L7X<edZm#$>G_+(I6LqRlZ#;nfD)LTDkMv(N@|)8l1=p7yer~VpxfyJ%t{|Nc_!9r_dWm`1^AAwZzGt0&{0bqc-yM;Ap7Z0GEf@an3h-O3g-%{sa!2%9z~gvJjiJ^SZr52|ZtooOd>uA!F4&U7)p`W5xms}_xmxi6ihTD14VdoP)zMNN+gPU~D22Z{V4NwK*>T{|>q>+q{dE(lo=p7!?@6Z~qyU*&!G4ns!IBriv>Xe(&_*smqH%kGW~!p~<CQmgduCJ3+YX~pF3c1669%Iq7A8}>MkowOE^~`sCNEvB>vFZ`?{>Ayu&1lF_<fey>&HjnR(*uVYIV#ggI^Yp2lG$jx&S?8N$W*aZ}YXtrf4y+&bKQ>*OD6OAQ4Ig>z$>7b0aDl9(PE(jJA$8J@-@$9ebUHL2LwM3Dkz^n56=Dn0z~+C3E`>xrdUIp1WF!w366ID8yW?bB3#R5#A+N>*!ao4yuBM@n#LI7mrXx?)0P<=PrAY6eqIH8;sN3H;&J$VPF`K+t<kUsY32&JLQC5o6CnXT5^;g+@fes#?y=BWl{iB2#^bNy&>5x+`liF^=enpa|ui>HE3O~Lr##CJLthDB@IIRS_;>*4m6a3r|QQ|9Sr5lR5&EQ6@ovSMGwsDPTj%NtM@D1pFa@p-~Rofus$N!EAHQo%!Wr#Fd?J3GgEmF@d~0|yjx|g2rn&Gg4L)gmZ_{*zcONBE!+>er?7r25$->Gq`!0bikWR``JK4u#bWO{fUu;LT2>HIb$HjAuG}XkS}2b`d6nDqhap|eY$)qpDeZ3F!<VLX{t+G=M1xW|H`e-nCF!5OI8)XKuq_!|Zc1%~!_yRFAj#!p#R`kdo<OKhca31?gdj~0@c#dT^bbpren-rbg0x?PR9lRo&bS0=y9KEXAb2noZxDm#;aud;TrZ*{c{ok!=Bg4dMX_9P1G%^ga8LrF%61cqpTLYN7fFejCEP$+o{om7g2gO}6}8ZIy96o2lwzCf7NiXJNsx{Ul{)c0CP?uLCP)Qlmec#fwybrdUJ$2|AeANTl2m}|8V&=Oq(y;B%hKqVB&~W8fgALW{dTuWl5%8{l#Aw(83EI-JP>ms2uY(eK)=TGZ|1$IAxWPWalS+;akEYNG%qNje2G$o@eDaP30B;Z@|15SMzk~l(3PEnG#?8W_6^S+jqyGiZ_EzKe!e^h2yY4^hk%kKF~XsJU9z-(K$cGbzFC5lrR9>P-7~60K}Zmh8?GN&*RtLL9852F1X7a%F&w8h&wEx8-`NC9{zw6xTRot2I|XzOVc24D-+T+xSuSCE_M*sZn)!^|Yjy>S?rZmOyf-+qg%as+U##}qew?>N0xM7^2=8zYX1bKLtYcIOnG#I-NStAq>tx}G9g_6ir|}hWot%fo6&}iYfAKQ!74yDT0A!TuunssIleYDMspVSOkss41)GJ{H&b3st;{#Sm4cQjLyd#Dpml<3Ga+tLhxi}DaO}^ygA86z`5bMSc=}Fh$L2|{R9kuH_#T`rS1nec)z&)gBH3&s2Ha!QB2WPDCx&5dR3ZY{ibgGe|s5F)VL?_)&1F9c?OJt~}fSu=7xs0wnsu{k2#OwVyOg|>zEpjQZ!%eCb`vaY>qk2wNmD>_~AwcvA>^2Irh5RsmA9+aHYuk5vO-lh9S^l+R#D`zRm2wAGp|wJkOEcAL(&NV!S(Y_7;KHa*M~^J?AiEv~Q72ssu>|R0NH2I4iBSAjM(X)3bs1W}j3waEyH=xw1^B;<>oIb>Qixk5{v4a>5U6an``IOfjYc2~bj5X8o??e!h#>6HkW4ZLE(b`iG#y3N1!RTOR5Lt;q<}iJA(Yg07Jsxz?6ZWhhM+yQz#XYII4m;-EP9&ad0e7WQX8(PZ|=*rV&;dC<`|czufJ!HBY+^6Wl1&H(%>y!N|FQ0tcRm+&Ezt3O+}y1_0qvPzva73CY(s7z(ZX<kSTaEQKM-^O08sKiN7OAr{A{2pcXf=o`bx2h(K6Mmn8~AE|Ri6GXr?#B@hR(%Zhg)8j?w(%%I6i3$B-M(rjtIsBrXR1u3lT)$5f>ktvX-2bf$JN(s7w1wf$-CCl;U^hAq5a~g~<A60Xk>>L*^g$aR*9TX@M<;tC%qeT>Bnv!SSgM#N*x4$+0FnResvhDBgOf<k%{28}n8gWF+VuanJBy1)rKi9@^Ky<H_%Wq?8W{qwUOO%3QX1b>m%N6yZQ%hT$rQ8`5d92vn=Op))ia(jSt__&<yvQC}jOS{9>B+JEr7~*!i)i~+9@qw!Q}46u6&l#*Vag!NK(Z}^X^s(&%YEK++9wlwV~K$v)%o?(atC1R4jJbhXp$Us`{V>8)^&p^^#{1?DT{3+V4Dn)9XYKTF_&q62@tLf25`D%_#qr|8Kj-iLdCzZ7+Ovo(<S<bYP}4wj$@#QA_>tTv&b@C2G4F6L|tIxawW=Hlxs$k3lrs5Gw(0>Op1`#vS3(R@uq-HO*^6x!0kc^%)IZUd;?(}5z?=qqh!l-P$JW=9L{dZbr_^qbPTSv&kK=2`9+TPEXdeGa-1c;Ri`818Rv-F5pylCUa-;%<fmX)J@yTG)+SEMg$T{fH*FqQoAwOoTWuLk4(-cq-8XDP3{3fKhHn>iBkk7c&7Z}r18F#i!OLJ63FQ-n(?McjgyiN-Ua3Oc)X$1*mwIcyNyt>v9`zdHA0}TnJsbJv`CUf&a%Cok44G?Sh9i8~vM2|`_$tZK=+F&J+mjJ)&;GZYO@<(7Cer;bE=X{*m>_CVIO=uoi*=@QvsHj~o=>t&AEt|>aMu|S_aq8N2BY(LN`)_9EuQ_I77v5$-8}Db3)6`OwaKrK>c*qk&T6$J*Ie;B1C79bet&oO()P3+8Un<1S+Un%ZvpnebRSMJy2|dTLoSQJsqp3$snk2d<P$X(vP|pZwhGFzSc2rl_otVxP#B1Kt5zZuUMw}4`EAk_&fZjmY_k4Bi@`7u(pe<^A}9B|qLvIbXQX>HM}0_}hhix$f9`-F%@S6@=>007(H)uuOOwzfCNU{Gb@oNR(e2PAoKh7=2vijl5)@dw48Kf+ZM%t34TV#@$OaOE%wO!D5(J-REMzZ!0`=VTnRCD?pjxJ=vtWW@0mV)u=Ssi^++pt&4#y;8NvZ+e!}KLlt8H|UrJ&8{I|!$GrD=fLTo+BZma0VF?mE8xhG8b%ZBvaABnlQ_vNU+2r~3`8OOikNDEr$(U)zh_oGcMX^5;UPFT#Uluule3zVw@8BG@{^8EC49AA4B5yM#&uIQ}#!*K*ARu=UxiyQHLdti2tE4Y?;NjdLdPjT#}V4Tlvk9xW7-kX%CI@)G6}&@2PeHwR+@sHAY&1P52JE=@Ocz^3(g_!sqk;67Cq2)dR`D!A`t@(}w!hiAu1mO>USx%;4r$R!9<j(iAJktU@Bw4zB<uAOz5<ZTU`qq-)Lfhl}DzW&+^a`C@^sf5wj2keK!6J<zpizn^+a-|RvuDkFOxEA~j*DFfP3?+*k$his=fMt%cqI!mXzXsVHB33mdl#|i%hVxh|0FdcYc{Y|&`5R~MGP2-vx8#@+n(FGsy}PSMJpigdDl>y^m6`*US87g+EuK(YB;8?&OU=Re1s863uH1mz>k~jUsfK|x?-X7IWlh0`5DMpzle`Ux%9`gHU@Wuspyt#|%~`)o&3Uy4zgNwnfkZyR0GwRvbi*rd&6;HS4vu6734n5THAj|v^V9-YbI4&^pqSm#OSNB?9-@tI>18rmS$ayXv;1vN-Oz>PrpC!i4ok1F?n{XbPqXw2j<y{T64sRxGd=fYgr(<)ibwH3eZZ1`jP<T1|G~Y`<vA1&@sM*U9^yY4(p)M02@of`6Wc;IX^{#BWq=2uHTVdrWVgdS9tvAlL|&zm!Bzi|u7-q?hYG4d6g*TF3IV-`Vw#A7J}d~;@rmsu2lx%%|8*d^#$&{F=HDrV;qH|06-rK0$uKB0!#szNeCY^}?D;fU7a5a`G%NIt6*Fiiep4+e`3wY%#3Og4pgv^TA~UyzdsIcuu%+dllSWVR?{?c9bWHr}Wf0DrZ(r2(8lb{sVHj22)&^qwHW-JJs}&NtsEx$y;S_9mR=p5xURLR{%{4F1C?5*v&d%U|zxB`I;`ZT{AP$jKmE<FpDF6%ab)`rjz}c&674kP8ikZOxd?-nYI;@31j`{dd${Q57Cza8_$R$WlWO@%oa}_1!Yybi-)CS~D=X4s<uoa->bL`mRq=~#Zom{0lf<WY2MSk~;Y8#KH<Y=Q7Z1r#Mtxh?8K$Zi0t1Pz-j|dq89G|N#&n%IMS`cGBvdHDAofMPBeXG*I#_sM(K-SCBPPXtoz+WekHqLy^azECYS?&{JUTL#PpDR%`YZQlcsDM_lNE2xx-mbIK^Z23SO%NzleWXyuj1A;4n4Tz_L_|D^jwz1vRR%`9cd;hVcS$$KEL&vGx~P*=vwDh2l;;rQe+Rbu>@TU}n-6Mu<M!SnbXA9!IrKFs?+ucyn=?=iO<oIVmbVwG!u4D!uKAk0&JkEQ&>60k*q0;Eg4gBxdy4NXF@x75zTYk2zP;QfqotZpK@Q~fqNRF$NX(|PRS0e=GJAMb)hR@lmo)Z<>W>lGR3cSJF#XCj6XFcuIC&;U8tw=ftoT@+sERSY^Bt*(th~uHm%INR$?*C<gZ^EW5dq3-0RWhaDsC^I0E<bf4mkJKDoF%b54NXOd_<zBa=tUxEqh{48^trw1Pt6r+*EL-EH5sG>yRg`W_6F^7jY%%$>M2}#n&zOU?I1MZw|MEu$IZ9qO5RXz{Eh8^*-JI(XW&(xSWMLYb6SiG9!d+|LBeq2S7S9RJtq&qM*1VeF!j;sO{1f(glDz$4UUIg*djb$1R{0L?&+6Ff6&r4lYmoFJDgk`HfEdzC-{FE2-_9$Xvt5@ApROwRj=FuU$})y9imzPC_zZxGtx=G#`=3@yJo#%65U+zf0yRW<7>`p%6}dD4IAdT?C2^6-lVrqj{B!ec`jUtawQ)>3ZCOC9rEcn7Lf|yrUjgE7y$WmJjC8xN0JV8wy5N@h_`}sQggLZ$2-;oFpeEBfkMAsp`X+yxg#?+@Y+n!cxhCBUbvMYOIYkvL+thqE@GTO2oQJ5MlXE5RG!xP#83&YIlH<8*TJJ3r9h#PYxHN=nW!0!Z>vDgOUsQf`B0t4qTP4=*15Lz@NtIE{rdn;l|z?*s1~>$Rkwnqd7}nL=lkvoXrt3a5DvR2OGO81`3A-2$S;X;f*k$du_4zHIj?*ebw~Beax%DU~a^kr;1h}*rq_snde;D=WpH%gb+);f;7q3LH;@gW@6oh-lV#wGHNVaJsdtFEWo(p^8<t_+;#~RD3YLc|IX-Ia~7)k!0WI~<!%=~Zu@(o=Jzy!()4ve#+ud#0RXLA8#9Xb0>`nJgP64b{JUAP)AtMa(LUn-+Fv}^fKDh&C$$nm1s#zR^n>>jUEzI2Z&(M>A=bwVI)gq9i_n~&320LFb)$bW@UL$Mj=;Y|vd68&vl_6we5X4`_l`gwXw%eqL}_R7BusOL0?RIq70wP}K7imcb-f18<1lY4AxNiZU>{Yi6zjdT_HZ8y5XSjr7pHRI!mps}oeides=uR{Db<B`bmrLuaHgUg2n<aHgYq5h+kwS_2ThJzI797yt9!~|+6+lB1P2A=Iy5pa9x!U?<HJz7;PmOLh-cL~5`rSba^|<=J<sMHy>wlPl2*JJmC!uC1F%^N<fRI6WT2d?wHN@Ysn``mN^J!8w%Bt3ytX3sVBTg#u$+!nD?RSV?({U2p$l!;{i~&Tba_O*vEgoYLG+Q`p`g>CmCW6uksJw2`g>!kvVJLDDnK<t0fUdAM7C85<tZ|~^lGSTui!o;i6T=drJ$<UEGDUBdPp7_^4s-;))Cs1u@TWLcs>obh;0y@aa8~Q;C;f`QK%?V%87F$Z$NI+2~H!*yfS5u539D}p&}J3o=35*RwNT8^}_~jDx`@e5fVKuFV#K}Pt!cXDNA<Lmwa_VyEhBLCx?&{irSJx3mY8>@Oh}lS_Q|YfnN^?5OlRrfts$?bQLOqk)T5Ss0Jep3-X_5RORn`x(YR<tKo#I!bE}k)jg6p4N<>5WCE^g4H$sxZdTy)aIh3fgF5LbI3!Rs!h?e0Fs82Kqne8=Dy=7;pu##=D_<eStzvj9a`>6HprC21SNOll@Gow8nzLZgu`cbcUv7k%T6hj<7s*$!h;`#qFDixtVG1pOdmD_sx#*$9`iDzm0d`;x#;ZGuGLhxm8kdKWxeoWhf?}h-UQ13xORZM4CHu)hcDw++;P*1O2OBR;56qRBouZ57+$GP_fqby$3;;9t<!&uCUO;3=*JvPfU#Hg$_1>(L1wwek!P7aCQcCeWBe9*<EwQT7J>mz3F`L3Ladj}RVju-hT1t7O(unc1ULuL3TopIUp?@XIFegd8F-3T?%$G~sEaku6gO?3H15(IWFGgva-w72#KY*ny4(OF~4<bS)ofNv{3@#*WYoAv>26W^W8DC4rCH2s8>7g|Os|t1?uu5B`&FPs^03r%-g_<+c0T5($Jv3i>Xu0&zsDFj~G&P%;({m*8Tve*XeB^SM9@;NGG~AxW$}AuKQM&oO8jB!zvW2_V`TzlZFWnP*Yl(gg4yLd1_Yu14q;rD21NnY(7bEthMkFjaM4glMT#83qHGc&4^<GH+vk(I`8kMfAkwdyEWg@FX>xrf$W``ZA=Qem$48r$KXG7F^Y`_1sHa_J7B4norf)A97x`KZ2UZN`k=UNTGfqu)9iOJW^u-7AOEUdHW-02@yF}q_pCZu1OkaponHd(tcAp$E)(<83SO2n|%bKjvK23WZxd)TTY1FW0^2Vzx90OXPHKcn@DG<HQbo56Q>AR$pwDLN8u-ywctscQI5bL<EXz>epb?uHo{Y^o59RbtjwpPKpm<x+($uMy?sb}WxFyRmM`*Yh!bouzqV0}Lva!bvr1^dLgcmO-WPo$2vY-n_zzs%-ykGXYbVe~@B9OuEJ!q34fY6$+!R!H&h@G1>-y(rOYaRlWx*wbSLI+80!+`y*}RuevpuqDTc(7Y)&gDC(+=v>R0FDqGY9VOm#jFnRdLx}j3-hDzD7pkzrelBGm+b6=7L9KbLlfDJ471uw;1jyu`n5@ma+ht)%q)i5v7nPF4k66#Os1jQ>JS`MO>5)Ge?^;1(5H*wj0H*sU)qY{`Jd-z1PI4dSG*7XTcd-j`AuWkgWRA<lWYS~b{JDN9fQ);JTY2#8e%T*bk6^@c6oV8dT2(E2HEctRGuDJ|n5V1#?dD@o7ZcE9(KXTm1geuyMSnq=7UCS^d2?`2HHKMD-6C^u(3&dMnTn0suW>oYmDliFw)&dWyj(S*fnTD*~XMG*6zr(qszHv|*Ra-YNzdvfqzB((HlaA&Iw43G+#ZvFZm`e`wY*zJe`}%;K-6^?!Jwg6jXFnFi8UVCm+2F{i9#$U|8LKlzBRDIp53AX0ZLzM-47943SU|O>GOn%z^0LDdu2Zizc`E+}8&H)*&ad_A-AeQTq-73<6|n;Bim~S_@2y`BiJraE4>a+Ty?~N=0EW$k4S)n#K?<oU*D2l!Q8vrRNU;j&hGEN-V%^a9Y^I12s5<ghP9NH>dx{RwDEV!UyUFiw{&q!eRhN#Hw9@pcW~=;%cc^*A%gKens=M+JU@@}6Avzl?C0{&CGG_-85#3Nl?irlQ+IuOxJ>Yfro6VZws_2ZnHCq@~!Z7y~Q}nG)i^4fKN$H(PZT7lZWzVfO#<)yjlCQ5{B{TC1GBXw($H8{P4+=$4`=AKAB5sqBe0mpa4W9-+xUcag1xD_YnEAB`IpW(rN6V*|fd#SfwU<Hi2gQ}XaMcoHYGm<RrB}(2@}bv7P}1#vRyfr%xB1Q>c@#6Q^aX%_l=z0Iwl#s8ku(mjY8c<#9m@;#d#hh6pn6@Z+;SZEV%DCLUYP9P6$c+z^opq&Rsp;OkVB;sUmPg?lHuB9IO<HcP8AtiQMg`}5hl;3g#zX!wpnma1{|ET1`c2;1fg44e5gkqAkzpM5L&YNscgAZlhw&D1x>ZinW?90hD8Y_$>Y!7a)9M7tXJmM77*!Dc7!XtsmPaKSn_7Mj5i*@k_&SF4Hl77HPm?(!kBel-2?Z&Drxi)9S64x2B#<`A2lWCRq>qpo6XRoERAFJIx$&ywD)?|I7h9+T&)y0<%22YEFo*0hzJLHEDPa4<x1yxQk#9oV5yCuW0}=cuA-oXqguC`qY3OXuk=xG^b^4zW{X&e8OD*fpGA#xO9x01kb7Q_=s26GHCPjp?D^4vkEx6TP}T;&vExsku|CK%ZV)0Q#xNWe4D|s0jnTY=q}tsg5m~NYWV@?wIv~<A_>l=_kY^-tD~QEFZFTIA%H|+|)UB{b^HS;v4yxK_+tJgh?I;t`Q1rY-!CnCn@%^f@LJTs7@>~tyRJ?!(=A#n&n5VT`1RI^vi&>6Iysv^iox#N6>m#)v>n4_i^;Cuu)>)MmsLxvef*pTn7$aKo6>Gp7_h<jD8h9MdXI=ALGv>c`M5|y(>3#RL4#-=w?z8Nm)1v^r^`EG|&IopD{rUHCIg+GdpptVQet&hD-PgWjK3#w!)~Iei|B)l(WLO|R9D-N}(IM7n^yri)y2W~mo+s%!G^RuUkp2xx4m*NSay?bJp2WJD!b*<<a!%ynMYUlSokG5+0uD$-w~`0YZ?Zdtx0uhN&}}JNJsd*{a0sXZ#j^$8*|Hcj&0Vokb*ZYCembuPHdbd3C5?(FPzQIV6U4gI))_h<OZwF<$j^>Ch-e96#epk3qH?h%fdoHL1vdFsS+QwEGa3^|?G`#OI_<og*-~B5Z;)eRciYsRcMs-yI#6AiTI!Qv63D{7tds1WqE@^v%LYUT4oJ*uC3+!^T{=-Au>8w@uex;Mx$hc@)#~8&Ya7eU4i^D?T67X{x<H3IqZpFd7*Wt*d)4gW#HY^SRt_89d#fgd9N<wS&(U(p(~2H9rzm!av~;=o_s)KXXiiKsFOeNJt=Q|`&jauS3j+4YG|HI)fpYccu#5o&8vDB1_gNW)qhF7-B6rTacCfQ*2}8t6try4_PZ*iesH4!amu@%dh$_w1HUW&*9H>B{T1*^dx=eduCGO~HlD!gcazh+WLCYl^%K}vDXWG4L(j!N?due4Yny;(-*nHnYj~rBhXdYL4G2N%J8V!?8yFC=S{8DFgwJEZYh}gyUH!5kztHNuxdKey7VQ<8$0p9D&d98E5Heg&WR8nkN9an>b7Mpyi)OP<w`i(4BG$V%&CqgR3reudWi1Z5T6{>VU;uB4+x|dUN9ofkn%D(8{g$m0%mlCaI*=<l~9I)rp(!g=g=Hvt7=Xu<_$DggsC`!Z#;f&5s7MhFZX5g&bG?nex`hlEV(^QJH29}-40h!ttU|}l{I|nogWo`5wl)lk@0C&=};C(Q=5M^ps<d)itk%Q~~H&gc2fj6bdq+iNd8&@}}9u083(mtd4YAvNY;_d3QD;YxXf4$1&7fYh4(MM_0(K~N{upF4|u`&b7XJ2DKSqpsEt1A<h-ij)+SEL?FF(_k{$;+A>J;fyj5<cgfZnEL%jl5_D{O|vDC%DZ>M8N6vR3vn$6k310b1i9$@7&ktJABCh`7i(Nu2us;pdK?`o^np+wp+m0Bj&dmj}Zu$X??290@KOVl*7490x>&Pf(CeZWin?VKdp2RJ~6K<eluj_;ciyC6VK`Gnt_#q#N1RUj<c3t%lB!*2Bev<PwwBatzj|cs`zsX*q>%lz^gR3f@-;%^>Yx_uK0=Gl)up$@NQZiK1b`u8E8d0H%q+7thX_2+n@IvO?+=VKBb;zDyDhg-ENC%Ad`i-Yt*?o@kwbXP_L|cCv{M3qE2UrX#uRCZ3-1#lyzUt&sw*_nfX%n<XxRs+Lh8trFB>Ud+n>WtHnu~Yh<s^k-7I+0?9{gr)2G7H=Pv9TqJJZitn&*owcB4$?M*uWRLlv)XqX2A$PUGXjd6WYotnj+Eh!nMYLV{J=-Ey#h&1wmxyYC(IWyPUpZS!%t6#!zh#lI2sSAL4^+!bgh`s$v5+K%!Mi-ePh4VnvmbzFTD0gS^R?Q;VQIt2E#dN4fjg*}-UknVx6(%*P|8GITsaD|3uaWlh9k-}merykDp1WzMg`(sNvBc$`5da}8SBwfw4iI#36blVvPhTCHd_%H511<&@)azGCBqeTrhAG}0r^lMVQYZ4Hx@mC_@^pRDhms9nc=`zd&yE;ROu+F?7L*L!nZh0)dN@3gz9L)qAHE;8ov=xkaz21M0k!AHO|18q;Lu;W~~$_zK?Ro_@;71a1p8sJriMNj1_POV}%XsbcqF5trzY^6`~8<<Pa?&f@Gc`USjoOAVPGvOh3x7ZErq<jA*0gme=Jz$*75HDS#-IsW;64^J)$91X8nH)znPEoviPm%4#S9UMweh`YvQ7ADBp-chnKTF%u1U({A%QR;>jy5QT7V2F}E+tpg<9NA$)w-JW8#f=IbMUb0#-e$9yKnAUZP@hLkLss^Y76NkxCw~sj?HwH-ZWsqViuFLZk=`sKPzur#MRU?xN<+h{CNez`3s<Zl`Qb?L1okB6rGsRDsVPKdXm{*VOznAk3R)b2cBNS{99^FSX{vZGIwO!%-?)>ACuCUfvSHqpLuhvi+2mqB>uA06yzM7CZ^!BJ`i@YS+U2eHrN*X><$Otk{AZk?d%R<q!1(g*aV!L^3nW&=G<7#*p+C*X_*bz|t<D`)jBZpl;m&QTvYg8|c7A#G(Iu!6rI%qkyDBP3Is%--@Au+kyB#Udz?CNJ2W>BjJK<OHx&`#=6YJ6KBF}Sh?OJG7-WEN$ymvvfWYFEEnky*K+#3-7Vn7?GoDF=BM(@ad9US7P)s(W%z@{PceD#7L>!bmNCB3vEeI6KO-SY7f-BP;iaC`pBx<tkA=*|}CAj#MI$M!FPYpM$l$Fmblt7TJsTj^Uu)5uLF{0vmSA#!758^}1>-5W!#qQXz#QTYg000U^i?5#@*Q3Kr!>4y~M}IAvadL(YTha5NN-S51LK0%EklD{ogR#F(ikh%ZC4Q+W$k*T0HTtZ*Dlodte0Pxp05nPg`KiA9zcR?)5O+8;6ps>&-|SW@7L?fMX=j&D2nsaB76d5;fhg{m}x^?nVn46g`ZES6QGh&A@uI8=I#j6W{+hbXggzaxj7Ujt(&pitef*WS@Czh0m3@EJe4P3Rn*uRN3gFMf+E>R<kbg`FO!iR%N^*xnwW$Mr|}JDl}zAN>MFX3ot%!dI~GZy%k?A&;}EZ$Cb-c9!Su$3K5w9l`we#}B{aj}BqIef;oyeSF%PJrMMK`}hld<?zL~k5A#i$HG^>ip$^N8)yICKK=&RD1q}aW`XRDw?E~}oXPzuo_R#>+b4J=6sxySPHV6SfES;98kfKD-+l6BTz(ao-^As&F^`{o>MQUQKKg9Z+fRNGf98@ROYbN8<+=XU7w1!~!Xd@CPe1qH{q*4v{3*V`PBB0I!oU2}uj3ov+Rc9UnZMJ|K96<z*|+}Zpa0x1KYPS>fA&#q_h+BkW`2gpAq?>L85RaDHr_t_>bl0h;C#M)_VxAmZ?3=N`Q@n4Z@>7+3E=Z<0-t{rg!TE4eH}iJ75@B-SclKQysp2xuD=ON`{G-F(BFRP%l5Zl@e-%t>o0%vAO8c6!8gDDJNTK7!u|He*MIfp-=CzFjDlfrzx>kv@PL*0_Se7q_Sb*IJj~bLrt?atA9q>*;%WVh?J~2Y#Pb!*v<lN>yN!CZ&|sBpIAtOc%rEr_OITR|mP<5n0?IVx998_Rl?=iX*7g(!(fkhp;q-EKJ-6njEM4odgL2hQ1a95H20bE)yxX>D6tmFFjw!f;Q)rOC;3)Dc@lGC_GF+e~M`D3Z`(YPPY42P=%Ozkl`kn*2Yvuc~7j;JWhg_`yZFzT41j2Xs1i`sEis0YZ`sp6;TwB+sakX8f{$j!CaUoT#;i;i4`qdeg5h{nV<T|g`sI<ndH7d(WSP+r@I)&3=<NMq!k&OXHd9n!Asn!8>U%0>%SPgwSv%;m7MriDfBz2&(&5KM;dV#E+2vI)f0%6Y;t9jAsE*}PDoOjrm4G{E%LD-CljrHA=-ftl6u&oC8c0Yd}bB2*PSglx}K(Vp9H*0%6;SAuL5kEhXcT3<D!J>|H-_n5boNl*fvhRwysU;Antv(TaBg=h2HH^Bib&$=%C9?V-)KBEtWH$|KKwF|x0!wL2-O4BwnZ4cNSvVbYmWMFNDqV&1>Y0)*g0avp7Uv?e8~<b>MWnNt5j3pdD|?LQeUW*I10Yz@mKw~Kf_{wrFq)bCCoiqnM*dFz{LgZXPdeLsBg>s8j`np_`?%Q4H89dkqrNk6x+bXXWn}oy#BvAMU>aVqyj~lhWiP~gU|u35G`|eqTj0-L7Pv$-rCd&kIxX$7&JcgJYwl~U0+Apu1Ir?;?_7Hyy!8Ia8~cp)-bgp!Y~y?n40OOK+BJyzr|<5^8=0+-d{Gw$`0*oO4@hy%b_6B?(tK%cpW-JYmv;tAwXgS;KcL6*qJnBu`}f)Xy7ahxE9><-=B#pqsJzfs0~Lq_OD1N^gyrQKx+mb=?SA)FT<o9y{H@X69sEuK?%%qu-=prIyZ{qh`U9E1)d%G{xdv5mQN;9L2JgMvPhW`lU-H#<yV;~Lw&pbBYny{B-@RQ~J->NZ)*1djA&#0Q4$}Q+s!HP;wP^5=%?aLc>}s}7?aZgsXNs>|Gl>-)?@t@QD@4^;T`bvW1c}e<GnK&O@2ntfV{4ZcPxEFKh-pX_z#OffHl{xvb%HchiCcDRyih#DfjiTS<gtkNXjj{rVF;ZOT@5H)$CW87l?4QMUmHicSk1+Nf>}`9)E#}P3=uyZk^)5iv{nVE@0}e{F;!Cp(SRvR+EKK5W=}xeD7I`h?yoYHbW0k}8NNqDKm*-v*ywaPlXa`ay0|NqNJaxXk9({2*)A6;d#)0pjrL9E&YA9B$(h^b=PXv(HeZEXx9l2<Cm#KD6*-oY4cNfxR}yK5R+ew}=o8KS1)&154F+Im`ppOV&GcqMKY!teS1kv)t)n08@-|<6g|Jzd;34Lj&bkzNVJwknHQQjtZg1MDJh_UFZ7PWXM#J0$6bZ`e27&dty4xuqqZ7`eFmm=12{bTN5g6X<>Gd6yq5)vNDvxddD*y_^p}kh<jC%3(1}x^QrUdUUlPyiVPxlRPFf8k7aK3MtMAU+mjgbi6Zc$Lk%K0Qf!rc=;-I;j`jzrD6#NH7j3S*l&muhsfBV1B#|CkfqOus-sHPw+qpEb>Y0b1Q0`6qt9k8?$^1)yHKiY{+}b&6M6@5;SF>|NeZ!0T151n3t5#wxf|@#-=|Wf>7%Y}HFK${Iro+Ym`H51qknKsTjVw&hjR(f3W&)C)V{MiEBUFUvD(tD(-bMIMn<WY|H}1#gc3JDVvB3Jk^CM&DwEaIp~`=S#ZFIg7&)`la|YqgXTo3me9(E(iPE?&z$RRk)|BgSzS()6$C~S_U*>TCY-QXq;=$a9j-MjBY57fF31Mbyocj1oVo+wbrkgA)(L+>Xq?FT(d!Dqyy9&gKUUoh0#1)XI}Mh30=tMEMYca8dv$NViHn?v#+Ks)>4=;u3W8{LgLCRJXJ#FV2$2tDY#eK5HWyC+GUG56<1-MM4`Fa@S}2hP#Wqv*wM>YpA0I4TXj$v=q!QSt1F5oXSIm!?Q(h%h2w=qs5M3LcSG4X-oToIGSw-%e;Q<}DH>WGMw3;RmgS1np|jP?&7(p_2EBm|r<!~`87jQO;>bGnOxIIcxqkKEqv@1JbO*A~X=7a_l_F#r3}wGFoS(0yN~(63q6P+VRa=<Kvx$2|xNu*ca+lSOLbC?px1bp;YmSRPINeH0rRX?@(3y2mE38K|A~S4`i|nUi`=MtUXGy46*TbwI=6?XPP|SqL7Q>yL)$GL}X-8fQqgBz;w3;&zfDw5NP)*D<amwr!DYAxFV&dPvy2Rw(UNUgQmthHKfaBy~1a$^DUtTLnq2%&K)!!E3<i!t@LCae-k{|38Ft18;H5wua71q7EX`SBEs6r4gkC7Vujam;irB7c111tO@>oTv<zfHbg(hk`NGf*!WeZG}S%W8nP)?fqBeGIJ#oLIgZMkz6r$VF2J%7rM(f+We6-@5k(miymw4_MI10PdHap~gQwK3SGjzyinV3JlB?&v|mvYYNZTs#m6@c^wJ4G;53@V?)1XftSa%63&-5b6>{2eg=$S$VJ)-7QJ50XN;FF-hwO_xm^AURqeGy*y(O;&sO^dyRKI7KE?Eev=#<CtuQ}XhQlgvundQ?7kiH8Y@Ob2mD*!EP1IhOsRNyNS#9(d4ahT!&JO>6*G*BLvRvi+tZ>!|JF9@&2<?$IG9-lnV-)zImMCwC*IqT&L-k6yP&HOi0DCO0HMQ+_H0;2@!o)y_8Q*!7Nd2{H5A0P|BCo`<1+qhyYSd)&IzMQaW2q*9<T*&RN1Fx}o@E=KDEn>w9-y;rZ+Mb>iJA&zo=8WLN?(ZX%u$(b1eo*%xoMcU<aO>498+B^NRfaX`}VO;s3kk0<a)EdX`RXtN>f{g!@+bb3&QK|qMxF&7pFI9KrXTHH_ht+1HkDW1;e}sYDm*47x`vlfeeGpih}iOqbTmL%I*TCQgq}fq-ZNhrl1l^<QLi_df%ytRw_z005e&r$V%6i@?z+iN>Q-ZK;5jj*vz^_;I?-sq2u!*X)(1h#j$Vua>Xn1qXa^g;AGailBH6*DrB^NDb_qrRv>Z4Cxl6Lla!=EfjQ~Puol>vN%fv%moFDxW`T!w<?Pv8DMc{S&+z*4WK_PTDHEf|3bF;OEpBeoJT1=9V@om>Hw)$x`)+~Wu0$0>ruW!>!?0W25z0rNS9e>dC+f;xxPTg<9BwR{lq}LXF4CoIz~YBQkK15H=UMjkvKt`PN=JF@I86G)!hh#CqhEK^q2zPA)pMEM4>9LvryJ9@V~;m7et?%XMuBy34#J+9wt78y4j})&%3$iY$f$^<L&}{phbGRiMUEJ(-{FlGi_9=SH5<^2(bcgJEx!V_Jx5TVK>(I3WK;oCq=7zm5c$J+P>J+GSZERvn@#SQpQR&GsKov3MTxswZta&++gEY&j7&ePBMaZ_G=Rkc&kl=^qR^nJK_mLxv8Tciy;q23Q>US+i)#CbK-$w{YVQoJJfAye;d_&VW~?Yw50HBfhg5ITg|Uy}5vjhU429{i(A`nFX()EB)HGCs5PCL8<|~lc(l=1p&}uncMcjYi@XY^nNaBvwrhM}|q#1<+0=&r!Z!2AV-n`Iqboo1-M`ia|$7s51#kbf&%L4aJ>Dksoj9SBrn5#P=8iS{XtWefqy@C+t;%GbHP16;ixLRf(|6$-Wtau1oKWvZpBGJ;q+0Bc$=f*bAJMaKjJcQ@jDlOwT#_{3OUsshS@0pDZIMY#9bY><fz?$LtDZ8Qz>R6qw?$xl3<we2iQ$&qjLbtoim-*4Fr-pAdLr{@VR8%nUDBF*>04XnX$zqMncQoKEPJ#dSh{B3IQn{FtnRHMLQoErK$x%HQ%vrz7p5Ttp3>`oP=bng5!o;vvzcJRueh0lqWyClAL}CWS?HKGG1Z$->nEe*(>bQ9Z@fBd84JB7ss=qV9u&fgB$FI$(+P@@Tqs;e4hR`TGy*F}*Mtf)A5RG2n88||NI@HU^AsW5DGjNPXd%d=3TiUPJ?}c{%>?Jc~USjKN=(SB^?sP3&e&^a2F1>TztS02k8Y0+Z@l)E`^LF^Wj_hairH<LWpOxjiyho;8n%{?EpQLWLCFI8qm$=XpDHiIJS0~LMNO<2cloiDc?A>#Ff8=YH%6lVUv-{{F9<y@}1=O?#cAUEh@2)dXs;d3}lTZ}@R8YFW=fEx#B~E1cCm%T+oak*pdI`No4y1vl0RaA4puvfH1{z#QXWSb|=f|wS{q1l6FJ6Jq2L"
GLYPHS = ast.literal_eval(
    zlib.decompress(base64.b85decode(_GLYPH_BLOB)).decode("utf-8"))


def _spans_multi(contours, h, evenodd=False):
    """Yield (y, x0, x1) integer spans for the union of contours.

    Non-zero winding by default (outer contours and holes wind opposite
    ways, so holes stay empty); even-odd when asked (rings).
    Spans are pixel columns whose centres fall inside, clipped to rows
    [0, h)."""
    edges = []
    for points in contours:
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if y0 == y1:
                continue
            edges.append((x0, y0, x1, y1, 1 if y1 < y0 else -1))
    if not edges:
        return
    all_y = [p[1] for c in contours for p in c]
    ymin = max(0, int(math.floor(min(all_y))))
    ymax = min(h - 1, int(math.ceil(max(all_y))))
    for y in range(ymin, ymax + 1):
        yc = y + 0.5
        cr = []
        for (x0, y0, x1, y1, d) in edges:
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                cr.append((x0 + (yc - y0) / (y1 - y0) * (x1 - x0), d))
        if not cr:
            continue
        cr.sort(key=lambda t: t[0])
        if evenodd:
            for k in range(0, len(cr) - 1, 2):
                yield y, int(math.ceil(cr[k][0])), int(math.ceil(cr[k + 1][0]))
        else:
            winding = 0
            start = None
            for (x, d) in cr:
                prev = winding
                winding += d
                if prev == 0 and winding != 0:
                    start = x
                elif prev != 0 and winding == 0:
                    yield y, int(math.ceil(start)), int(math.ceil(x))


def _tile_fill(tile, sw, sh, contours):
    """Fill contours into a binary supersampled tile (255 = inside).

    All contours go through ONE sweep, so holes (which wind opposite
    to their outer contour) stay empty — filling them one at a time
    would paint every hole solid."""
    for (y, x0, x1) in _spans_multi(contours, sh):
        a = max(0, x0)
        b = min(sw, x1)
        if b > a:
            tile[y * sw + a:y * sw + b] = b"\xff" * (b - a)


class Canvas:
    """An RGB canvas with scanline fills and a rotation transform."""

    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        r, g, b = color
        self.buf = bytearray(bytes((r, g, b)) * (w * h))
        self.xform = None  # (cos, sin, cx, cy): clockwise rotation

    def set_rotation(self, angle_deg, cx, cy):
        a = math.radians(angle_deg)
        self.xform = (math.cos(a), math.sin(a), cx, cy)

    def clear_rotation(self):
        self.xform = None

    def _apply(self, x, y):
        t = self.xform
        if t is None:
            return x, y
        cos, sin, cx, cy = t
        dx, dy = x - cx, y - cy
        return cx + dx * cos - dy * sin, cy + dx * sin + dy * cos

    def _set_span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        r, g, b = color
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = bytes((r, g, b)) * (x1 - x0)

    def polyfill(self, points, color, evenodd=False):
        pts = [self._apply(x, y) for (x, y) in points]
        for (y, x0, x1) in _spans_multi([pts], self.h, evenodd):
            self._set_span(y, x0, x1, color)

    def polyfill_multi(self, contours, color, evenodd=False):
        pts = [[self._apply(x, y) for (x, y) in c] for c in contours]
        for (y, x0, x1) in _spans_multi(pts, self.h, evenodd):
            self._set_span(y, x0, x1, color)

    def fill_rect(self, x0, y0, x1, y1, color):
        if self.xform is not None:
            self.polyfill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color)
            return
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            self._set_span(y, int(x0), int(x1), color)

    def rect_outline(self, x0, y0, x1, y1, color, width=1):
        # Pillow's rectangle box is inclusive: the outline runs inward
        # from the box edges, so the exclusive bounds are x1+1 / y1+1.
        self.fill_rect(x0, y0, x1 + 1, y0 + width, color)
        self.fill_rect(x0, y1 - width + 1, x1 + 1, y1 + 1, color)
        self.fill_rect(x0, y0 + width, x0 + width, y1 - width + 1, color)
        self.fill_rect(x1 - width + 1, y0 + width, x1 + 1,
                       y1 - width + 1, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        # Pillow's wide line is a band of `width` pixel rows/columns
        # centred on the segment, with the extra row on the down/right
        # side for even widths: perpendicular offsets run from
        # -floor((w-1)/2) to +floor(w/2)+1. The segment's endpoints are
        # inclusive, so the far end (larger dominant-axis coordinate)
        # is extended by 1px along that axis.
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length == 0:
            return
        nx, ny = -dy / length, dx / length
        if ny < 0 or (ny == 0 and nx < 0):
            nx, ny = -nx, -ny
        lo = -((width - 1) // 2)
        hi = width // 2 + 1
        if abs(dx) >= abs(dy):
            if x1 >= x0:
                x1 += 1
            else:
                x0 += 1
        else:
            if y1 >= y0:
                y1 += 1
            else:
                y0 += 1
        pts = [(x0 + nx * lo, y0 + ny * lo),
               (x1 + nx * lo, y1 + ny * lo),
               (x1 + nx * hi, y1 + ny * hi),
               (x0 + nx * hi, y0 + ny * hi)]
        self.polyfill(pts, color)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        # Pillow's ellipse box is inclusive: the shape spans
        # [x0, x1+1) x [y0, y1+1) in continuous coords.
        cx, cy = (x0 + x1 + 1) / 2.0, (y0 + y1 + 1) / 2.0
        rx, ry = (x1 - x0 + 1) / 2.0, (y1 - y0 + 1) / 2.0
        n = 72
        outer = []
        for i in range(n):
            a = 2.0 * math.pi * i / n
            outer.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        if fill is not None:
            self.polyfill(outer, fill)
        if outline is not None:
            inner = []
            for i in range(n):
                a = 2.0 * math.pi * i / n
                inner.append((cx + (rx - width) * math.cos(a),
                              cy + (ry - width) * math.sin(a)))
            self.polyfill_multi([outer, inner], outline, evenodd=True)


def _glyph_bbox(g):
    xs = [p[0] for c in g["c"] for p in c]
    ys = [p[1] for c in g["c"] for p in c]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def measure(text, font_name, size):
    """Ink width/height of text (bounding box of the outlines).

    This is NOT Pillow's textbbox width: textbbox's width is the
    advance-based length (see text_length). The ink box is what the
    circular-text tile centring needs."""
    f = GLYPHS[font_name]
    s = size / f["upm"]
    baseline = f["ascent"] * s  # anchor "la": y is the ascender top
    pen = 0.0
    x0 = x1 = y0 = y1 = None
    for ch in text:
        g = f["glyphs"].get(ch)
        if g is None:
            continue
        bb = _glyph_bbox(g)
        if bb is not None:
            gx0 = pen + bb[0] * s
            gx1 = pen + bb[2] * s
            gy0 = baseline - bb[3] * s
            gy1 = baseline - bb[1] * s
            x0 = gx0 if x0 is None else min(x0, gx0)
            x1 = gx1 if x1 is None else max(x1, gx1)
            y0 = gy0 if y0 is None else min(y0, gy0)
            y1 = gy1 if y1 is None else max(y1, gy1)
        pen += g["adv"] * s
    if x0 is None:
        return 0.0, 0.0
    return x1 - x0, y1 - y0


def text_length(text, font_name, size):
    """Advance-based width of a string, as Pillow's getlength /
    textbbox width reports it: sum of advances plus kerning between
    adjacent glyphs."""
    f = GLYPHS[font_name]
    kern = f.get("kern", {})
    s = size / f["upm"]
    total = 0.0
    prev = None
    for ch in text:
        g = f["glyphs"].get(ch)
        if g is None:
            continue
        if prev is not None:
            total += kern.get(prev + ch, 0) * s
        total += g["adv"] * s
        prev = ch
    return total


def _rasterize_glyph(canvas, font_name, ch, size, pen_x, baseline_y,
                     fill, pre=None):
    """Draw one glyph; pen/baseline in local coords. `pre`, when given,
    maps local (x, y) to canvas coords before the canvas transform.
    Returns the advance in pixels."""
    f = GLYPHS[font_name]
    g = f["glyphs"].get(ch)
    if g is None:
        return 0.0
    s = size / f["upm"]
    adv = g["adv"] * s
    if not g["c"]:
        return adv
    contours = []
    for contour in g["c"]:
        pts = []
        for (lx, ly) in contour:
            x = pen_x + lx * s
            y = baseline_y - ly * s
            if pre is not None:
                x, y = pre(x, y)
            pts.append(canvas._apply(x, y))
        contours.append(pts)
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    ox = math.floor(min(xs))
    oy = math.floor(min(ys))
    tw = int(math.ceil(max(xs))) - ox + 1
    th = int(math.ceil(max(ys))) - oy + 1
    if tw <= 0 or th <= 0:
        return adv
    sw, sh = tw * SS, th * SS
    tile = bytearray(sw * sh)
    scaled = [[((x - ox) * SS, (y - oy) * SS) for (x, y) in contour]
              for contour in contours]
    _tile_fill(tile, sw, sh, scaled)
    r, gg, b = fill
    for ty in range(th):
        cy = oy + ty
        if cy < 0 or cy >= canvas.h:
            continue
        for tx in range(tw):
            cx = ox + tx
            if cx < 0 or cx >= canvas.w:
                continue
            ssum = 0
            base = (ty * SS) * sw + tx * SS
            for sy in range(SS):
                row = base + sy * sw
                ssum += sum(tile[row:row + SS])
            if ssum == 0:
                continue
            alpha = ssum / (SS * SS * 255.0)
            i = (cy * canvas.w + cx) * 3
            buf = canvas.buf
            buf[i] = int(r * alpha + buf[i] * (1 - alpha) + 0.5)
            buf[i + 1] = int(gg * alpha + buf[i + 1] * (1 - alpha) + 0.5)
            buf[i + 2] = int(b * alpha + buf[i + 2] * (1 - alpha) + 0.5)
    return adv


def draw_text(canvas, x, y, text, font_name, size, fill):
    """Text with Pillow's default anchor ("la": x is the pen start,
    y is the ascender top). Kerning applies between adjacent glyphs,
    exactly as FreeType does for a Pillow draw.text call."""
    f = GLYPHS[font_name]
    kern = f.get("kern", {})
    s = size / f["upm"]
    baseline = y + f["ascent"] * s
    pen = float(x)
    prev = None
    for ch in text:
        if prev is not None:
            pen += kern.get(prev + ch, 0) * s
        pen += _rasterize_glyph(canvas, font_name, ch, size,
                                pen, baseline, fill)
        if ch in f["glyphs"]:
            prev = ch


def draw_spaced_text(canvas, cx, y, text, font_name, size, fill,
                     spacing=6):
    """Text centred on cx with fixed extra space between letters."""
    widths = [text_length(ch, font_name, size) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw_text(canvas, x, y, ch, font_name, size, fill)
        x += w + spacing
    return total


def polar(cx, cy, radius, angle_deg):
    """Point on a circle at the given angle (degrees, 0 = east)."""
    ang = math.radians(angle_deg)
    return cx + radius * math.cos(ang), cy + radius * math.sin(ang)


def draw_circular_text(canvas, cx, cy, radius, text, font_name, size,
                       fill):
    """Characters along one full circle, each rotated tangentially.

    Matches the old Pillow version: each glyph is drawn in a 120x120
    tile with its textbbox width/height used for the tile offset, the
    tile is rotated clockwise by (deg + 90) about the polar point, and
    placed there. The tile origin was truncated to integers by the old
    compositing call, so the rotation centre here is the truncated
    tile centre."""
    f = GLYPHS[font_name]
    s = size / f["upm"]
    count = len(text)
    step = 360.0 / count
    angles = [-90 + k * step for k in range(count)]
    for ch, deg in zip(text, angles):
        x, y = polar(cx, cy, radius, deg)
        w = text_length(ch, font_name, size)
        h = measure(ch, font_name, size)[1]
        pen_x = (120 - w) / 2
        baseline = (120 - h) / 2 + f["ascent"] * s
        ang = math.radians(deg + 90)  # clockwise in canvas coords
        cos, sin = math.cos(ang), math.sin(ang)
        tx, ty = int(x - 60) + 60, int(y - 60) + 60

        def pre(px, py, _cos=cos, _sin=sin, _x=tx, _y=ty):
            dx, dy = px - 60, py - 60
            return (_x + dx * _cos - dy * _sin,
                    _y + dx * _sin + dy * _cos)

        _rasterize_glyph(canvas, font_name, ch, size,
                         pen_x, baseline, fill, pre=pre)


class PassportCard:
    """Paints the Detail Passport card onto an RGB canvas."""

    def __init__(self):
        self.base = Canvas(SIDE, SIDE, PALETTE["navy"])

    def frame(self):
        c = self.base
        c.rect_outline(26, 26, SIDE - 26, SIDE - 26,
                       PALETTE["gold"], width=4)
        c.rect_outline(38, 38, SIDE - 38, SIDE - 38,
                       PALETTE["gold_dim"], width=1)

    def header(self):
        c = self.base
        draw_spaced_text(c, SIDE / 2, 62, "SYMPHONY  ·  PRELUDE",
                         "bold", 26, PALETTE["gold"], spacing=8)
        tw = text_length("DETAIL PASSPORT", "serif", 58)
        draw_text(c, (SIDE - tw) / 2, 100, "DETAIL PASSPORT",
                  "serif", 58, PALETTE["white"])
        c.line(90, 178, SIDE - 90, 178, PALETTE["gold_dim"], width=2)

    def profile(self):
        c = self.base
        ax, ay, ar = 150, 246, 52
        c.ellipse(ax - ar, ay - ar, ax + ar, ay + ar,
                  fill=PALETTE["panel"],
                  outline=PALETTE["gold"], width=4)
        iw = text_length("K", "serif", 62)
        ih = measure("K", "serif", 62)[1]
        draw_text(c, ax - iw / 2, ay - ih / 2 - 6, "K",
                  "serif", 62, PALETTE["gold_bright"])
        draw_text(c, 228, 202, "NAME", "bold", 20, PALETTE["gold"])
        draw_text(c, 228, 226, "kalamaenaja", "bold", 58,
                  PALETTE["white"])
        draw_text(c, 228, 292, "PASS", "bold", 20, PALETTE["gold"])
        draw_text(c, 228, 314, "Prelude Pass  № 042",
                  "bold", 34, PALETTE["gold_bright"])

    def seal(self):
        """The FIRST NOTE stamp, tilted -8° about its centre (512, 560).

        The old version painted the stamp on its own layer and rotated
        the layer; here the same clockwise rotation is the canvas
        transform, so every seal element lands in the same place."""
        c = self.base
        c.set_rotation(8, 512, 560)
        cx, cy = 512, 560  # layer centre (220, 220) composited at (292, 340)
        r = 200
        c.ellipse(cx - r, cy - r, cx + r, cy + r,
                  outline=PALETTE["gold"], width=7)
        c.ellipse(cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16,
                  outline=PALETTE["gold_dim"], width=2)
        draw_circular_text(c, cx, cy, r - 34,
                           "★ FIRST NOTE ★ SOUNDCHECK ★",
                           "bold", 26, PALETTE["gold_bright"])
        nw = text_length("♪", "bold", 150)
        draw_text(c, cx - nw / 2, cy - 118, "♪",
                  "bold", 150, PALETTE["gold"])
        ww = text_length("FIRST NOTE", "serif", 40)
        draw_text(c, cx - ww / 2, cy + 28, "FIRST NOTE",
                  "serif", 40, PALETTE["gold_bright"])
        draw_spaced_text(c, cx, cy + 96, "PRELUDE",
                         "bold", 24, PALETTE["muted"], spacing=10)
        c.clear_rotation()

    def melody(self):
        c = self.base
        draw_text(c, 90, 796, "MELODY", "bold", 20, PALETTE["gold"])
        draw_text(c, 190, 792, "My 8-note melody", "bold", 26,
                  PALETTE["white"])
        x0, x1, y_top = 90, SIDE - 90, 836
        gap = 13
        for i in range(5):
            y = y_top + i * gap
            c.line(x0, y, x1, y, PALETTE["muted"], width=2)
        slot = (x1 - x0) / len(MELODY)
        positions = []
        for i, (name, step) in enumerate(MELODY):
            nx = x0 + slot * i + slot / 2
            ny = y_top + 4 * gap - step * (gap / 2)
            positions.append((nx, ny))
        for i, ((name, _step), (nx, ny)) in enumerate(
                zip(MELODY, positions)):
            c.ellipse(nx - 11, ny - 8, nx + 11, ny + 8,
                      fill=PALETTE["gold_bright"])
            c.line(nx + 10, ny - 4, nx + 10, ny - 58,
                   PALETTE["gold_bright"], width=4)
            if i % 2 == 0 and i + 1 < len(MELODY):
                nx2, ny2 = positions[i + 1]
                c.line(nx + 10, ny - 58, nx2 + 10, ny2 - 58,
                       PALETTE["gold_bright"], width=7)
            nw = text_length(name, "bold", 22)
            draw_text(c, nx - nw / 2, y_top + 4 * gap + 18, name,
                      "bold", 22, PALETTE["white"])

    def footer(self):
        c = self.base
        c.line(90, 946, SIDE - 90, 946, PALETTE["gold_dim"], width=2)
        draw_spaced_text(c, SIDE / 2, 962, "FIRST NOTE  ·  DETAIL PASSPORT",
                         "bold", 22, PALETTE["muted"], spacing=5)

    def render(self):
        self.frame()
        self.header()
        self.profile()
        self.seal()
        self.melody()
        self.footer()
        return self.base


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def save_png(canvas, path):
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(_chunk(b"IHDR", ihdr))
        fh.write(_chunk(b"IDAT", comp))
        fh.write(_chunk(b"IEND", b""))
    # The grader requires output files to be mode 0644 (readable by any
    # user); do not depend on whatever umask the sandbox happens to set.
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img = PassportCard().render()
    save_png(img, path)
    size = os.path.getsize(path)
    print(f"wrote {path} {img.w}x{img.h} {size} bytes")
    assert img.w <= 1024 and img.h <= 1024
    assert size <= 1048576, "entry.png exceeds the 1 MiB gate"


if __name__ == "__main__":
    main()
