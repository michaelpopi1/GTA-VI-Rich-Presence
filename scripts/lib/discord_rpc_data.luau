--!strict
-- Companion preview lookup data for GTA VI Discord Rich Presence (places & vehicles).
-- Auto-generated from places.json and vehicles.json; loaded via require() by discord_rpc.luau.

local Data = {}

local VEHICLES: { [string]: { string } } = {
["00408EADCA42BEF4"]={"Seacab","Boating"},
["006FB8715D528CAE"]={"'19 Buffalo","Driving"},
["01707A893E970344"]={"300-H","Flying"},
["01A1AE9AB2380F78"]={"Dominator","Driving"},
["036FE6FD0A3959A0"]={"Pulsebike","Riding"},
["04183F18C5BB63B7"]={"Bus","Driving"},
["047F7E807B407545"]={"Outlaw","Driving"},
["0664E3ECEF2012C2"]={"'72 Cliffhanger","Riding"},
["071F190F26C024CC"]={"'83 Moocher","Driving"},
["074C429DDE950BC5"]={"SFB 1000","Riding"},
["08B52B6B0C6D8F2C"]={"Chavos XS","Driving"},
["090032E09079F6FE"]={"Bison 1800","Driving"},
["096412BE222F408B"]={"'98 Feroci","Driving"},
["0969E976D376E60B"]={"Landstalker XL","Driving"},
["0AF5430C4343839E"]={"500","Boating"},
["0BB9FDEFC4BDE3DB"]={"Police Riot","Driving"},
["0BC314DB3E5FF14F"]={"Sandking XT","Driving"},
["0BF60E4074345147"]={"'72 Picador","Driving"},
["0D9CA116D9C1B64A"]={"Metrotrain","Driving"},
["1064EA864C37F874"]={"Swamp Blaster","Driving"},
["10880FEC5B245C35"]={"Airboat 09","Boating"},
["109C27150483CB0F"]={"Dorado","Driving"},
["10B562DEC1E138AA"]={"'67 Dominator Buggy","Driving"},
["10D323D555AC74DB"]={"Sanchez","Riding"},
["1226EFAFEE3CCE80"]={"Granger","Driving"},
["12AD0BECCB5DE87C"]={"Garda","Boating"},
["132AA45AE110FEDB"]={"Torlan","Boating"},
["13BE53D008CE965F"]={"Yakuruna","Boating"},
["14A504B2366C4081"]={"Dump","Driving"},
["14B868D41CBF2B96"]={"Fortune","Boating"},
["15A062E3FD993486"]={"Trailer","Driving"},
["1798B68C10F9C5D6"]={"Riata","Driving"},
["17CBD2686317A450"]={"Taco Van","Driving"},
["17E47FD641C94862"]={"Sultan","Driving"},
["1894B0C683E7E218"]={"Squalo","Boating"},
["1A57DBC37E9F7092"]={"Greta","Driving"},
["1AE7FB9402B19C09"]={"Trailer","Driving"},
["1B71D2901009EB57"]={"SuperVolito","Flying"},
["1D2791CEE56C976B"]={"Annihilator","Flying"},
["1D607A69053F1E1D"]={"Sea Enchantress","Boating"},
["1E24E10BAA8F013A"]={"Lifta","Driving"},
["1E4C5B339626C217"]={"Gauntlet Hellfire","Driving"},
["218ED6596DF2B209"]={"Marshall","Driving"},
["21D5061307A28EDC"]={"'78 Journey","Driving"},
["22E9AE3CD4DC5EFF"]={"Hydroblast","Boating"},
["233129AD7F008CCF"]={"Astron","Driving"},
["2334AD44ED971FF4"]={"Schutzen","Driving"},
["23C17EE8ED35894A"]={"8F Drafter","Driving"},
["253F459366E7DC59"]={"Dibnah","Boating"},
["2559BA9E0E35B891"]={"'95 Trotter","Driving"},
["263BED25BE0A4AFA"]={"'80 Impaler","Driving"},
["27169B29EB40B641"]={"Cargobob","Flying"},
["272CFEA2B47C0A26"]={"'70 Reclaimer","Driving"},
["2B33B0680B745963"]={"AML C2","Driving"},
["2C2AED8CDC208C27"]={"'85 Blista","Driving"},
["2C53994D504CB073"]={"Reclaimer","Driving"},
["2D3AD15FD56BCBC0"]={"Voyager","Boating"},
["2E0B7176D1978A5C"]={"Dubsta","Driving"},
["2E5F37F8732E594F"]={"Mule","Driving"},
["2E6077A8514A5F6C"]={"Quad Trailer","Driving"},
["2F81C06CC0A606B0"]={"'32 Hustler","Driving"},
["30034415462A23E1"]={"Vigero ZX Convertible","Driving"},
["303FCE14BF767611"]={"Alvino V1","Riding"},
["321B763D05866BAD"]={"Cypher","Driving"},
["32C29D59D28ACF7A"]={"Nepa","Boating"},
["334A71C4C0F2E29E"]={"Primo","Driving"},
["36A5593334CF0B3A"]={"Trailer","Driving"},
["36D5B35F2DB4DECF"]={"Airmule","Flying"},
["370BE17E0B6B7ED5"]={"Sugoi","Driving"},
["37BBC46694970469"]={"Wastelander","Driving"},
["384976E3228FB145"]={"'99 Fieldmaster","Driving"},
["3907B800D6180FB1"]={"PMP 700","Driving"},
["3A3B70BC9FAEDEE9"]={"'67 Yosemite","Driving"},
["3B0670BEA7102573"]={"Ambulance","Driving"},
["3B2B126772B99471"]={"Inflatable Flamingo","Boating"},
["3CBD42C50F146E14"]={"Boomazoom","Driving"},
["3D45E1E69EC09232"]={"'72 Tulip","Driving"},
["3D4C96A3B2BD14FE"]={"Boat Trailer","Driving"},
["3E06C57806FDECD2"]={"Asterope GZ","Driving"},
["3E44C05A19E2EBBD"]={"APC","Driving"},
["3E6C5CF47EB6609D"]={"Lectro","Riding"},
["3F0D910B190DB6FC"]={"'80 Yankee","Driving"},
["3FF96578A9E94CCE"]={"'77 Manana","Driving"},
["40992EE4E6B8203D"]={"Baller ST-D","Driving"},
["42DC813EB4C33611"]={"Kamacho","Driving"},
["4491DD0C59FF2889"]={"'61 Sungrazer","Driving"},
["449A8943A9DA8B26"]={"MB2-10","Driving"},
["45F41128D3E3CCE2"]={"Growler","Driving"},
["460AE9E4BC7992D1"]={"APOC","Driving"},
["475005FA83394E3E"]={"Crusher","Cycling"},
["4788466D317AC90C"]={"L35P","Boating"},
["482842F930E9CB85"]={"Trailer","Driving"},
["4892BE1F9E76DE37"]={"Banshee","Driving"},
["48AE8B3AD2BCF538"]={"'68 Stallion","Driving"},
["4956E53AFB9AE09A"]={"'85 Sentinel","Driving"},
["4987C27AFC041E6D"]={"Ambulance","Driving"},
["49BCB0CD2D5CEE43"]={"Dashound","Driving"},
["4A107770FE63D53A"]={"'07 Buffalo","Driving"},
["4B07DB8965F39AB4"]={"Trailer","Driving"},
["4B82320CC5293143"]={"Verus","Driving"},
["4BAA0F622BBAB2AD"]={"XLS","Driving"},
["4C4015FEB328AF2C"]={"'85 Futo","Driving"},
["4D2A4F546914F0A4"]={"'74 Vamos","Driving"},
["4D7D198C1208432D"]={"Kit Car","Driving"},
["4F0A932DE35A0E73"]={"Ridgway","Driving"},
["4F973E5E23201EB3"]={"'92 Patriot","Driving"},
["5003005B5D442414"]={"'84 Bobcat XL","Driving"},
["502184DCCEADEC47"]={"Manchez","Riding"},
["503D4B6178ED53FF"]={"Schafter V12","Driving"},
["51FE21298AB08763"]={"Lombike","Cycling"},
["5206C866C9A12887"]={"Trailer","Driving"},
["524EE43F28963650"]={"Trailer","Driving"},
["53A3F4AE497E0C3B"]={"Furia","Driving"},
["5414B212485DF7C9"]={"Sandking XL","Driving"},
["541613F9417C82BA"]={"'96 Infernus","Driving"},
["56A1339AB42CC155"]={"Azure","Boating"},
["585D8E38D55ED8B4"]={"Iota","Driving"},
["58FC7079F9A30ABA"]={"Police Maverick","Flying"},
["590417B30B283C70"]={"Kayak","Boating"},
["590D9A862B150F3B"]={"Trailer","Driving"},
["59428F74A4FF74E6"]={"Shasa","Boating"},
["5C11A6E01395A464"]={"Sedna","Boating"},
["5C47104599AA0B25"]={"'65 Dominator","Driving"},
["5CC62112F58B4E42"]={"Ragno","Riding"},
["5E5E5958D4AD69D2"]={"Boat Trailer","Driving"},
["5E9E7A5F19DC7A1A"]={"'65 Buccaneer","Driving"},
["6034E585C058FD02"]={"'95 Bison 900","Driving"},
["606B327520962239"]={"'78 Tulip M-100","Driving"},
["61E7A0A5901B7F5C"]={"Ripley","Driving"},
["64784D26585B4C19"]={"Freight Train","Driving"},
["64C00B97DCD65192"]={"Aphid","Cycling"},
["65A46D35B8A9CFAD"]={"'70 Ganado","Driving"},
["67A1CBFE0ADDFD54"]={"Mammatus","Flying"},
["684A6B97B6B0AC27"]={"Bus","Driving"},
["6B51DDE796318472"]={"'65 Chino","Driving"},
["6C0088BE0B1440A1"]={"P-996 LAZER","Flying"},
["6CA96923A869BA29"]={"'93 Arcturus","Driving"},
["6D2E53BDC0867BE1"]={"'98 Burrito","Driving"},
["70D54E4D43616BCB"]={"BMX","Cycling"},
["719E595BD68E4625"]={"020","Flying"},
["71C465A140565342"]={"Jetmax","Boating"},
["72373068D9E0599E"]={"'98 Stanier","Driving"},
["72439F02BA1A9AC3"]={"'67 Transgressor","Driving"},
["7261F9EAA39B720E"]={"Maverick","Flying"},
["72B512241F9BB986"]={"Shifter","Driving"},
["72D7BF7ED381CA0C"]={"Dominator GT","Driving"},
["72FF33CB56CBAFCB"]={"Caracara 4x4","Driving"},
["736D06980A834213"]={"Carbon RS","Riding"},
["743D62FABE07D567"]={"Hemming","Boating"},
["7859CDC26928CE2D"]={"Caddy","Driving"},
["785D0AEFE4DFABBB"]={"Crake","Boating"},
["786497C08FD081F8"]={"Pontoon","Boating"},
["78BDE0055076A5DE"]={"'85 Woodland","Driving"},
["7929BE798B1D0469"]={"CB69","Boating"},
["7BC49229355A3150"]={"'64 Mamba GT","Driving"},
["7D26ACDBD3BCB481"]={"Trailer","Driving"},
["7D409A35DAD5745B"]={"'77 Phoenix","Driving"},
["7F6580222551992E"]={"Wheelchair","Driving"},
["80E3E11FE143AFD4"]={"Erode","Cycling"},
["813B4B530E463889"]={"Brigade","Driving"},
["81641535832FBD74"]={"D7700","Driving"},
["81BDC927EE9C8D03"]={"Bison","Driving"},
["81C17FD1616D25F4"]={"Akane","Driving"},
["82626DC593D0A997"]={"DZY 80","Driving"},
["82DB2B6C2C21A79A"]={"Swift","Flying"},
["833F7939ECB6A4E3"]={"Rhino Tank","Driving"},
["879E06ECBD2569E2"]={"Gresley XT","Driving"},
["87B4C6DC5B0F23AE"]={"Sprayer","Driving"},
["87B6C9B709DD0B2F"]={"Esskey","Riding"},
["896C98E9E590C2EB"]={"Yosemite 1500","Driving"},
["8970C692A0DAE75C"]={"Trailer","Driving"},
["89A0FB6C8537830E"]={"'69 Gauntlet Custom","Driving"},
["8AB3B730A31FA764"]={"Trailer","Driving"},
["8B94586263CA99C1"]={"Bus","Driving"},
["8BE72B3190F3264E"]={"Valkyrie","Flying"},
["8DB3B5E206EACA67"]={"'85 Emperor","Driving"},
["8EA8FC103C513F9A"]={"FAN-E","Riding"},
["8F3AF4A6D6096AE5"]={"Bison 3800","Driving"},
["8FDCF2BD589C7CA0"]={"Rental Bus","Driving"},
["8FFF5E427EB5B1CE"]={"Trailer","Driving"},
["910B1F8191B0BE04"]={"Jugular","Driving"},
["9132B1FA6B156C7C"]={"Emerus","Driving"},
["93081C85322F5E40"]={"Spreader","Driving"},
["94A0AD092C470C9D"]={"Avarus","Riding"},
["95419D130DB9CFC8"]={"Trailer","Driving"},
["964E35F77D2E6F77"]={"Buzzard","Flying"},
["9694FFEC76339500"]={"'74 Youga","Driving"},
["96CED66C211414ED"]={"Aleutian","Driving"},
["96E180FBD7265F71"]={"'79 Youga XL","Driving"},
["96F79E5E3405B7E9"]={"Coquette D10","Driving"},
["973E6181F0D879DD"]={"Tailgater S","Driving"},
["98616824B640027A"]={"Thrax","Driving"},
["98DF87F7F6F8963D"]={"Rebla GTS","Driving"},
["9B5FFA9D722EF2D7"]={"Rhode","Boating"},
["9C1EF98E53D915CF"]={"Freight Train","Driving"},
["9D6CE81487AAFE39"]={"Freight Train","Driving"},
["9E726DFFC8D22DEC"]={"Sovereign 107","Riding"},
["9F174535F0776A5B"]={"Pumper","Driving"},
["9F29DF31FB88898F"]={"'95 Bison 900","Driving"},
["A01897A6CC17886A"]={"Toros","Driving"},
["A10BB1F7EDA7D841"]={"Streamer 216-C","Flying"},
["A12D0ADFB58E0BC1"]={"Shamal","Flying"},
["A2D98D0BFF75BABB"]={"Hauler","Driving"},
["A31EFFE428B7274C"]={"Nightblade","Riding"},
["A3BA78A119B73731"]={"Guardian TX2","Driving"},
["A44599A225B944EE"]={"Duster","Flying"},
["A4E829B7E368EF47"]={"Nimbe","Riding"},
["A50F1E0137DD851F"]={"Montagne XL","Driving"},
["A63BAA8E11CBBCFF"]={"DZY 200","Driving"},
["A6476A758597B199"]={"'72 Deviant","Driving"},
["A71A14DE62ABC578"]={"Sea Sparrow","Flying"},
["A7F6AF9F0637077C"]={"'95 Cheetah","Driving"},
["A8E5B3B75595F855"]={"Rubble","Driving"},
["A8F68CE7E46E0D83"]={"'95 Impaler SZ","Driving"},
["AB50F48174204E80"]={"Carbonizzare","Driving"},
["AB82B7E169E2278E"]={"'97 Penumbra FF","Driving"},
["AB8A9425D879B1C4"]={"Montagne","Driving"},
["ABC6A0AF403D7B74"]={"Zombie Bobber","Riding"},
["AC66DA55BED1EB5F"]={"Baller","Driving"},
["AE4C6DB4025AB2FE"]={"'77 Bandito","Driving"},
["AEBBE86DFF3FAC68"]={"'82 Crawler","Driving"},
["AF87F68524660D3C"]={"L20S","Boating"},
["AFB9906D03F76A66"]={"Sojourn","Driving"},
["AFBE251620DAF34D"]={"Dodo","Flying"},
["B0BE6E84D970FC62"]={"'71 Parkland","Driving"},
["B1AABBE379E6C06B"]={"'97 Benson","Driving"},
["B237161F01B3A9AD"]={"Boat Trailer","Driving"},
["B30F87FE30CA5AC0"]={"Transient","Driving"},
["B59FFDA014CF5C1A"]={"'32 Golfer","Driving"},
["B65A13C589DAA389"]={"Inflatable Tow Ring","Boating"},
["B6D4DCD1E5ACCBE0"]={"Vitello","Driving"},
["B74B3DC9EF39491E"]={"'81 Walton","Driving"},
["B8A9409BD69C586C"]={"Scorcher","Cycling"},
["B93E52D4DD9036FF"]={"AML 205","Driving"},
["B961DE72C18EDF77"]={"'82 Caddy","Driving"},
["B9B9435DF4F32CE5"]={"'55 Bobcat 500","Driving"},
["BACEFD457E065833"]={"Marquis","Boating"},
["BBE573F0B7DA49A8"]={"Double-T","Riding"},
["BCAF15C845737BDD"]={"Vivanite","Driving"},
["BD6121AD56729DC4"]={"'99 Stockade","Driving"},
["BF0A70C52349C98F"]={"Stanier G2","Driving"},
["BFB1B6CF400D352A"]={"Mesa","Driving"},
["C38702A78B32861B"]={"Shuttle","Driving"},
["C4B9356855245200"]={"015A","Flying"},
["C5101D817A676095"]={"'56 Slamvan","Driving"},
["C5BD523449A93C6F"]={"Flatdeck","Boating"},
["C5D7B9CD1CA9D5DE"]={"B3000 Excavator","Driving"},
["C5DFEB180225A12A"]={"Tempesta","Driving"},
["C6046E50D9AAB079"]={"Boat Trailer","Driving"},
["C63881012176A9D4"]={"'72 Enduro","Riding"},
["C6886898E7AAE4AF"]={"Aerobike","Cycling"},
["C7D11853C8F8DDBD"]={"Trailer","Driving"},
["C7F646CD87F9A2F4"]={"FCR 1000","Riding"},
["C82C4ABAAC7897A2"]={"S23 CCS","Boating"},
["C90B5928E300DA7F"]={"Cruiser","Cycling"},
["C9B18CF6B7CCF553"]={"Dominator ASP","Driving"},
["CA0D7CD291657C2A"]={"Como","Boating"},
["CAD62DB35E82D608"]={"Vectre","Driving"},
["CECE28CC3ED61D3E"]={"Spritz","Driving"},
["D13C87879EDBAE35"]={"'88 Comet","Driving"},
["D15B07BA93B816BD"]={"'50 Hermes","Driving"},
["D1AC77F0E14DBC67"]={"Volatus","Flying"},
["D3A19CECE719C563"]={"'90 Elegy","Driving"},
["D71B36A1BD18A62C"]={"'64 Coquette","Driving"},
["D8AD81C94214C243"]={"FR36","Driving"},
["D955DFF62D34D472"]={"'20 Impaler","Driving"},
["D97CB42A0C5CC67D"]={"Paragon","Driving"},
["D9B8ECE077B55D68"]={"'92 Grouse","Driving"},
["D9DFB2A33DCC6CD0"]={"Packer","Driving"},
["DA58F0E6EFC40711"]={"Animus","Driving"},
["DB4399E43A1C19DE"]={"Bulldozer","Driving"},
["DB8CB92A4CBA3353"]={"Trailer","Driving"},
["DDAEB6DEB3F0CBDA"]={"Trailer","Driving"},
["DDED95FD84DEC483"]={"TR5000","Driving"},
["DDEF8843112B2F92"]={"Biff","Driving"},
["DEAC79748CD8CB2C"]={"Contender","Driving"},
["DFEDAFE6AF0544CA"]={"Jubilee","Driving"},
["E056CAF6ED883052"]={"Hydra","Flying"},
["E083106878133705"]={"Nimbus","Flying"},
["E0E74980BEB45423"]={"'59 Devanity","Driving"},
["E10EC77986103679"]={"Cavalcade XL","Driving"},
["E1548070616D0EAA"]={"'73 Injection","Driving"},
["E2DB600C92AC9F01"]={"Zorrusso","Driving"},
["E335F1738A073FEB"]={"TH42 Telehandler","Driving"},
["E35F4C932B2E9C3F"]={"Windsor Drop","Driving"},
["E37CF089BDAFE9F0"]={"Neon","Driving"},
["E5735C4129014981"]={"'55 Stanier","Driving"},
["E6D023B848F1A02C"]={"'84 Rebel","Driving"},
["E72C86983FEF4C16"]={"Lowline","Driving"},
["E8C66FF6F335D9C2"]={"Clarion","Boating"},
["E9C20F736C4ECA84"]={"Boat Trailer","Driving"},
["EAA63C6E490A96D5"]={"Granger 3600LX","Driving"},
["EAAF21F38026627D"]={"Coquette","Driving"},
["EB823EA1DAEE0460"]={"Cretacean","Boating"},
["EBFC100021CE01E2"]={"'90 Lasso","Driving"},
["EEBAE6AD3830E800"]={"Airport Bus","Driving"},
["EED924E131E0F119"]={"700 GT","Boating"},
["EF09B242B682B9A9"]={"Furrow TC 2350","Driving"},
["EFA16C1FC306C197"]={"'81 Phantom Custom","Driving"},
["EFBDE46D13A6E565"]={"Boxville","Driving"},
["F061C09618DF81F2"]={"Comet S2","Driving"},
["F1F7FF01F23FE089"]={"Rumpo","Driving"},
["F2126B1FE8E6E83C"]={"Raiden","Driving"},
["F213540D1A44A7F7"]={"Penumbra","Driving"},
["F2AE22B4FF884488"]={"Bogan","Driving"},
["F3482F1C2BBA4F6F"]={"Mucker","Driving"},
["F5CCDB992CA0BFD0"]={"Airtug","Driving"},
["F6A2671DB763F034"]={"Allander","Driving"},
["F72D33977C9E3BBB"]={"Street Blazer","Driving"},
["F859BABFBA9680C7"]={"Intruder","Driving"},
["F8725D4D916C3935"]={"Montagne Pickup","Driving"},
["F93024C990FA5BEE"]={"CR5013","Driving"},
["F9C61F0E90752BED"]={"Mallard","Flying"},
["FA7E8F53297907DC"]={"Tao","Boating"},
["FBE64412FD712CE6"]={"Speedo","Driving"},
["FC18BB001EEEAB2F"]={"Schafter S","Driving"},
["FC18EF4CCE88602D"]={"Itali RSX","Driving"},
["FC6D3606FCE5C4B4"]={"Freight Train","Driving"},
["FD47A5EC186F2E11"]={"V-STR","Driving"},
["FD51227D82ADB62F"]={"Trailer","Driving"},
["FD7543F31248CA3A"]={"'82 Ruiner","Driving"},
["FD9FB6022CD2E727"]={"'70 Riata","Driving"},
["FDA9BEA1D416F987"]={"Blast","Driving"},
["FDC2384703533C75"]={"'86 Rancher","Driving"},
["FDF0D712CD97F52C"]={"'95 Hellion","Driving"},
["FE29572E616C25AD"]={"Trailer","Driving"},
}

-- Flat stride-5 table: { name, tier, x, y, z, ... } (compact & fast to index)
local PLACES: { any } = {
"7th Avenue Garage",1,-1406.9,-698.5,3.7,"Atlantic Court Garage",1,1825.4,1020.5,4.0,"Bayside Apartment",1,-466.6,1231.9,3.8,"Big House Storage Inc",1,-610.5,739.5,3.1,"Bonita Court Garage",1,1510.8,2053.2,5.9,"Caledonia Boulevard Garage",1,-670.7,1385.5,3.7,
"Del Rio Boulevard Garage",1,-978.3,1382.4,5.0,"Diablo Roofing",1,-1365.0,-378.2,4.2,"Domestic Timbers",1,-1820.4,442.5,3.7,"Jason's House",1,-2350.0,-5536.6,7.1,"McClane Garage",1,-2349.5,-3426.3,9.7,"Mitchel Auto Center",1,-5449.5,3593.8,68.5,
"NE 15th Street Garage",1,-343.4,1709.1,3.9,"Paradise Garage",1,-3988.6,-3005.9,5.2,"Pegassi Residences",1,-28.6,-939.3,9.7,"Pegassi Residences Garage",1,-2.9,-1002.5,5.3,"Persistence Road Garage",1,-1709.2,2634.0,14.0,"Port Gellhorn Motel",1,-5362.8,3483.1,67.3,
"Port Gellhorn Station Garage",1,-6626.4,3654.5,5.4,"Scuttlebutt Drive Garage",1,-2326.7,-5702.2,4.4,"Shore Court Garage",1,1951.1,862.3,4.7,"Southside Storage",1,-1410.8,-1281.4,3.4,"Store n' Bolt",1,-2919.6,4216.1,24.3,"Thompson Court Garage",1,1655.1,443.3,3.6,
"Vela Rota Drive Garage",1,-6836.0,16.8,9.5,"Watson Bay Safehouse",1,-2202.1,-5238.6,3.5,"Wyatt Motors",1,-2681.1,4032.7,25.1,"247 - Bayside",2,-419.9,1620.9,4.7,"247 - Belville",2,-1798.2,2701.9,19.4,"247 - Downtown",2,-896.9,105.8,12.8,
"247 - Emerald Springs",2,-3374.1,-3374.1,13.4,"247 - Emerald Springs",2,-3371.4,2815.5,12.8,"247 - Hamlet",2,-2223.0,-3187.8,10.9,"247 - Key Lento",2,-2000.4,-5352.8,8.9,"247 - Millport",2,-1426.3,6359.4,98.9,"247 - Ocean Beach",2,1801.1,310.7,4.6,
"247 - Port Gellhorn",2,-6361.9,3532.1,7.7,"247 - Waning Sands",2,-305.4,4236.7,6.2,"247 - Washington Beach",2,936.6,2906.2,6.6,"247 - West Vice-Dale County",2,-4486.6,223.7,11.4,"A Better You",2,-1236.2,2895.6,11.4,"A&L Surf Mart",2,1945.0,1314.8,4.3,
"A-Roamer Wild Coffee",2,-6593.0,288.9,9.1,"A-Roamer Wild Coffee",2,-2794.3,6755.8,118.7,"ACPC",2,1764.7,905.8,3.9,"Acai Dreams Balcony VIP Bar",2,1998.5,-313.6,131.5,"Acai Dreams Rooftop Bar",2,1958.5,-329.0,132.0,"Acai Dreams Rooftop Bar",2,1976.1,-327.0,131.9,
"Acai Dreams Rooftop Pool Bar",2,1973.8,-306.1,132.0,"Acai Dreams VIP Bar",2,1987.0,-323.5,131.9,"Adventure Golf Desk Deli",2,-3877.4,705.3,5.7,"Adventure Golf Desk Deli",2,-222.7,-71.4,3.3,"Aficiona Dough",2,20.8,164.6,2.9,"Aichi Condominiums Outdoor Gym",2,1468.0,2638.2,23.0,
"Ajax Gym / Lawton Theater",2,1413.7,1766.2,22.6,"Ajax Gym Deli/Cafe",2,1418.0,1746.7,13.6,"Ajax Gym Poolside Bar",2,1463.1,1753.7,14.2,"Akio Hotel Poolside Bar",2,-387.0,-1253.8,5.8,"Albany Hotel Outdoor Bar",2,2008.8,1785.3,8.3,"Albany Hotel Poolside Bar",2,1640.6,2382.1,4.5,
"Alderney Joe's - Bayside",2,-417.7,865.5,2.9,"Alderney Joe's - Downtown",2,-301.9,163.2,8.3,"Alderney Joe's - Salton",2,-1980.2,157.3,3.3,"Alderney Joe's - Waning Sands",2,-205.6,4015.3,5.8,"Aleja's Cafe",2,-1227.1,218.5,1.0,"Aletha's Panaderia Y Cafeteria",2,-5558.1,-1453.5,40.3,
"Aletha's Panaderia Y Cafeteria",2,-2839.2,763.3,4.4,"Aline's Thrift Store",2,-1018.6,1429.4,4.6,"All That Glitters",2,-304.3,93.2,4.3,"Alleyway Coffee",2,-6861.2,146.4,12.5,"Alpha Convenience Store - Belville",2,-797.6,2942.1,7.6,"Alpha Convenience Store - Gellhorn",2,-5281.9,3577.0,64.9,
"Alpha Sports - Downtown",2,-666.2,-282.0,52.8,"Alpha Sports - Ocean Beach",2,1587.2,239.7,15.0,"Alpha Sports - Ocean Beach",2,1719.3,-145.9,4.0,"Alpha Sports - Ocean Beach",2,1726.8,1181.9,5.0,"Alpha Sports - Ocean Beach",2,1815.8,1315.2,3.9,"Alpha Sports - Waning Sands",2,-154.3,3953.7,5.8,
"Ambrosia Liquors",2,-3224.3,4261.9,29.9,"Ambrosia Police Impound",2,-2888.3,4299.7,24.3,"Ambrosia Raceway Park Bar",2,-2966.0,4635.8,25.4,"Anakala Sam's",2,-2462.0,4174.0,23.9,"Annabelle Hotel Champagne Bar",2,-777.6,474.6,4.4,"Antonio Produce",2,-2762.1,769.1,3.8,
"Arcadian Bar",2,-641.5,141.6,26.8,"Art Shop Acid Front",2,-2951.2,-6369.7,3.5,"Asian Fusion",2,-6331.1,3292.3,5.8,"Atlantide",2,-7880.6,4633.2,13.4,"Au Courant",2,-1204.2,-1749.7,4.0,"Aunt Zola's Soul Food",2,-942.5,1303.8,3.7,
"Aural Expert",2,1576.3,512.1,3.5,"Aurum Condos Champagne Bar",2,-658.3,-822.2,4.6,"Avery Pawn",2,-6373.2,3845.0,18.4,"Ayoka Jewelers",2,1658.7,1340.8,6.2,"Bakunawa",2,-7623.6,4557.8,13.6,"Bareback Bronc BBQ",2,-3244.5,4361.0,28.4,
"Bargain World",2,-6366.4,2774.5,11.4,"Barnacle Beauties",2,-3205.4,-6680.6,7.7,"Barra Rosa Drinks Stand",2,2045.5,-262.6,4.8,"Barra Rosa Pool Bar",2,2057.0,-278.4,5.4,"Barrage Gun Supply",2,-6422.8,-6346.1,2.8,"Beach Club Cafe",2,1669.1,-1650.7,3.9,
"Beach Please",2,1570.1,1310.1,7.2,"Beach Rose Apartments Poolside Bar",2,1163.0,998.3,6.1,"Beach Rose Apartments Poolside Bar",2,1202.9,840.4,7.3,"Bellissima Hair Salon",2,-2811.0,755.5,3.7,"Bembe's Kitchen",2,-353.2,43.7,3.1,"Best Priced Electrical Supplies",2,-938.3,1647.0,13.9,
"Beta Audio and Electronics",2,1788.9,1316.7,3.9,"Better Bread",2,-6408.8,367.1,8.1,"Biff's Gun Supply",2,-3298.3,4242.7,32.3,"Big City Coconuts - Waxman Island",2,257.3,549.9,6.9,"Big Shots",2,-2323.9,-3397.3,10.1,"Biker Hideout",2,-2028.0,3903.8,26.1,
"Billie's Key Lento Gift Shop",2,-2388.5,-5858.5,8.7,"Bimyou",2,-775.4,-573.1,3.1,"Black Bear Cafe",2,-4097.8,2808.0,10.3,"Black Eagle",2,-2578.3,1371.9,9.4,"Black Spot Tattoo",2,1798.3,965.8,4.0,"Blanc & Giroux",2,-287.5,2235.0,4.3,
"Blazed Burgers",2,-2780.4,744.2,4.5,"Blazed Burgers",2,-26.1,71.0,2.9,"Blend Coffee House",2,-1251.4,-1622.7,8.1,"Blessed Food Market",2,-1100.3,1203.6,6.2,"Blood Sugar Tattoo",2,-2744.5,4365.1,23.5,"Bodega De Mora",2,-1175.9,-1732.5,4.0,
"Boiled Peanuts Stand",2,-4892.5,6649.2,103.7,"Boiled Peanuts Stand",2,-4833.4,1893.9,12.3,"Boiled Peanuts Stand",2,-4832.5,-3357.4,3.1,"Boiled Peanuts Stand",2,-3771.7,4907.6,18.4,"Boiled Peanuts Stand",2,-2958.9,-3254.9,9.9,"Boiled Peanuts Stand",2,-2774.1,7324.8,71.0,
"Boiled Peanuts Stand",2,-2748.7,784.0,4.5,"Bonds Bistro",2,-1280.6,-1626.7,4.3,"Brandy Carmine Hotel Bar",2,1576.6,2597.3,3.3,"Brewtiful Coffee Co. - Capri",2,-6807.6,197.2,13.9,"Brewtiful Coffee Co. - Downtown",2,-302.4,155.6,8.3,"Brilliant Cuts",2,-1273.5,2859.8,14.9,
"Brodies Snack Bar - Catalan Key",2,43.5,-1659.0,7.1,"Broken Oak Ranch",2,-2620.5,4179.6,24.6,"Brooks Boatworks",2,-6539.0,4290.1,3.5,"Brooks Boatworks",2,-6541.9,4324.9,3.0,"Buck Creek Country Store",2,-6864.8,544.1,2.0,"Buck's Burgers",2,-3774.4,4922.4,17.5,
"Buck's Jewelry & Pawn",2,-6426.3,3058.9,6.6,"Bump & Grind Coffee",2,-1375.2,799.3,4.4,"Bunch Farms Country Store",2,-4849.5,-3373.8,4.1,"Burger Shot - Downtown",2,-281.0,170.9,3.3,"Burger Shot - Ocean Beach",2,1720.6,187.6,4.0,"Básica Living Bar",2,1818.8,65.8,11.3,
"Cafe Orquídea",2,1707.3,1120.5,4.3,"Calique Rooftop Bar",2,1906.9,815.3,15.5,"Calique Rooftop Pool Bar",2,1933.7,830.1,15.5,"Callus - Capri",2,-6934.5,326.4,12.2,"Callus - Decor District",2,-211.5,2243.6,3.2,"Callus - Ocean Beach",2,1438.1,1291.7,3.2,
"Callus - Ocean Beach",2,1765.4,634.9,4.1,"Callus - Waning Sands",2,-234.4,4036.8,86.3,"Calypso's Crab House",2,-1039.2,1590.3,4.6,"Cane Grocery",2,-2800.1,4369.8,23.2,"Capri Classic",2,-6633.1,-133.9,7.0,"Capri Country Club Champagne Bar",2,-7239.4,155.1,5.9,
"Capri Police Impound",2,-7095.4,248.7,7.4,"Captain Starlings Barber Shop",2,-2777.4,4334.8,24.0,"Carla's Pantry",2,-4871.5,-3430.5,7.4,"Casa Guardia",2,-1133.9,383.2,3.9,"Casa de Empeño",2,1770.3,1020.7,4.6,"Cash Flow",2,-6402.7,3912.9,17.6,
"Cash's Crawfish",2,-5195.1,-3237.7,4.0,"Cell Phone Zone",2,-737.8,888.1,3.3,"Chacey's - Downtown",2,-274.3,282.3,6.7,"Chacey's - Salton",2,-2320.1,158.7,4.3,"Chacey's - Southside",2,-1769.9,-2504.4,5.8,"Chang Thai & Sushi",2,-6701.4,-116.7,8.0,
"Chatfield Storage & Logistics",2,132.0,331.2,3.2,"Chez Lovelie Restaurant",2,-1246.0,1185.5,4.9,"Chicha's Cuban Cafe",2,-2876.2,773.0,3.7,"Chicky's Tiki Bar",2,-6322.5,-6533.9,2.8,"Chido! - Ocean Beach",2,1648.7,1339.9,3.0,"Chido! - Stockyard",2,-249.9,1783.2,3.3,
"Chihuahua Hotdogs - Balsero",2,-4774.5,4433.3,14.9,"Chihuahua Hotdogs - Downtown",2,-840.6,-61.1,2.9,"Chihuahua Hotdogs - Downtown",2,-361.0,-154.2,2.6,"Chihuahua Hotdogs - Emerald Springs",2,-4194.4,2652.8,7.7,"Chihuahua Hotdogs - Grassrivers",2,-3553.2,-2989.2,1.9,"Chihuahua Hotdogs - Key Lento",2,-2179.2,-5749.4,4.9,
"Chihuahua Hotdogs - Salton",2,-1423.0,-1456.0,2.8,"Chihuahua Hotdogs - Southside",2,-1604.0,-1947.5,4.0,"Chihuahua Hotdogs - Waxman Island",2,266.6,506.8,4.3,"Chuck's Tackle & Shot",2,-2143.3,-5533.0,5.9,"Chumbox Seafood",2,-2275.4,-3469.2,8.4,"Cigar Import",2,-1071.9,1269.4,4.2,
"Cirque de Cuisine",2,1933.7,830.1,15.5,"Claws N' All",2,-343.5,28.7,3.1,"Clip & Fade",2,-299.8,1807.7,8.8,"Coastal Auto Care",2,-3092.3,-6616.1,2.4,"Coastal Souvenirs",2,1806.7,505.4,4.6,"Cody's Famous Fresh Road Grill - Ambrosia",2,-2320.3,3796.9,26.0,
"Cody's Famous Fresh Road Grill - Gellhorn",2,-7389.1,2202.5,5.0,"Coffee Bandstand",2,-6975.5,276.4,13.6,"Coffee Break Cafe & Deli",2,-854.1,75.0,14.2,"Conch King Outdoor Bar",2,-973.6,1562.4,4.5,"Coquina Box",2,-277.7,-44.3,3.0,"Corked Wine Bank",2,1728.8,1015.2,5.5,
"Couples Tattoo",2,-6399.3,3630.7,7.0,"Couples Tattoo",2,-2742.0,4359.8,22.0,"Couples Tattoo",2,-2555.1,-3442.0,8.0,"Couples Tattoo",2,-2126.4,-5476.8,4.0,"Couples Tattoo",2,-1362.1,407.0,2.1,"Couples Tattoo",2,-1186.8,1114.7,2.1,
"Couples Tattoo",2,-1062.4,1396.1,2.1,"Couples Tattoo",2,-794.6,-296.0,2.1,"Couples Tattoo",2,-747.2,939.1,2.1,"Couples Tattoo",2,-385.1,1833.3,2.1,"Couples Tattoo",2,1800.1,977.2,2.1,"Courtyard Bar",2,-360.9,1729.2,3.0,
"Covgari",2,-306.8,2307.9,5.0,"Crastenburg Hotel Poolside Bar",2,-2758.2,-6368.5,20.9,"Craw Mama!",2,1703.8,1244.5,4.7,"Crimson Palms Champagne Bar",2,1574.4,2482.8,4.2,"Crop Circles Donuts & Coffee",2,-5918.3,0.4,5.5,"Cross My Heart Tattoos",2,-749.7,939.0,2.9,
"Crosstown Cutz",2,-628.2,1191.1,18.1,"Crown Jewels",2,-2821.1,723.1,3.8,"Crust Fund - Downtown",2,-387.2,323.7,3.0,"Crust Fund - Stockyard",2,-253.5,1827.7,3.4,"Crystal Beach Club Champagne Bar",2,1818.8,65.8,11.3,"Crystal Beach Club Outdoor Bar",2,2084.0,1372.9,5.5,
"Cuban Food Counter",2,-2785.6,735.5,3.8,"Dale's Shopwell",2,-6331.2,3305.0,6.2,"Dave's Pit Stop",2,-1506.5,-597.2,3.0,"De'Luge Swimwear",2,1876.7,853.7,4.5,"Delgado & Sons",2,-1835.0,374.1,4.1,"Delights Cabaret",2,-6378.7,3579.2,7.6,
"Delights Cabaret Bar",2,-6378.7,3579.2,7.6,"Dicken Buns",2,-5709.3,4237.9,24.6,"Dirt Merchants",2,-6404.7,2781.0,11.2,"Discount Liquors",2,-1987.6,-2160.9,5.8,"Discount Sunglasses",2,-2767.1,768.9,3.9,"Dock Ring Souvenirs",2,-303.5,-14.9,3.3,
"Doigt d'Or",2,1969.8,1121.9,7.2,"Doigt d'Or Champagne Bar",2,2083.4,1121.2,6.1,"Doigt d'Or Lobby Bar",2,1984.1,1169.9,5.7,"Dollar Domain",2,-2782.3,735.5,3.8,"Dominion Ink",2,-800.4,-297.7,2.8,"Donovan Banks & Co.",2,-1215.5,-1715.0,4.5,
"Dorado Pawn Shop",2,-1194.6,706.6,7.1,"Down Time Café",2,-811.9,-244.3,2.8,"Down Town Pawn",2,-777.2,900.9,3.8,"Dr Froogal",2,-383.8,1808.4,3.4,"Drip Drops",2,-1008.9,1489.7,5.3,"Druthers State Bank",2,-1393.4,2803.1,19.6,
"Dunk's Bar",2,-211.2,426.3,11.0,"Dutch Courage",2,-661.9,1218.1,3.8,"Dynamix Fitness",2,-367.4,1510.0,4.0,"Déjà Brew Coffee",2,-2651.3,-4659.2,2.6,"Déjà Brew Coffee",2,-270.2,1108.2,3.3,"Eager Beaver Express",2,-6344.3,2744.1,12.9,
"Easy Electronics",2,1842.6,1201.1,4.6,"Eden Grove",2,1966.0,1081.3,7.0,"Effluvia",2,1469.8,1339.3,43.2,"El Jardin",2,-264.8,-528.1,22.5,"El Rincon Notorio Restaurant",2,-1181.6,11.2,1.2,"Electric Boulevard",2,-372.0,1557.2,2.9,
"Electric Fang Tattoo",2,-385.0,1841.5,3.1,"Electronick",2,-770.8,-282.5,3.0,"Elena's Fruit Market",2,-2883.3,758.7,3.7,"Emerald Springs Country Store",2,-3993.4,2124.3,5.9,"Emerald Springs Country Store Gas",2,-5765.9,6619.7,16.1,"Emilio's Auto Center Food Store",2,-1098.5,731.3,5.4,
"Emilio's Auto Center Gas",2,-1090.5,721.1,5.3,"Empowered Electronics",2,-1331.6,2896.2,16.5,"Endzone - Downtown",2,-167.5,-99.7,4.6,"Endzone - Ocean Beach",2,1580.7,220.6,15.0,"Endzone - Ocean Beach",2,1731.7,434.2,3.4,"Endzone - Washington Beach",2,1879.6,1370.0,4.2,
"Eris",2,-187.1,379.6,27.0,"Eris",2,-214.6,397.0,11.8,"Ernesto's Pawn",2,-1658.5,-2077.5,5.9,"Euroform Automotive",2,-1151.4,-126.5,3.5,"Exotic Animals",2,-2478.3,-5968.6,3.4,"Fabiola's Unisex Salon",2,-1214.6,1133.1,12.0,
"Farm Fix Meth Lab",2,-1200.6,3728.3,35.4,"Fast Cash",2,-1193.2,226.2,11.2,"Fate's Brew",2,1730.6,-144.6,4.1,"Ferruccio Tucci - Capri",2,-6934.0,368.6,12.1,"Ferruccio Tucci - Decor District",2,-252.7,2211.6,3.0,"Ferruccio Tucci - Ocean Beach",2,1585.3,1310.1,3.0,
"Ferruccio Tucci - Ocean Beach",2,1857.6,688.8,4.7,"Ferruccio Tucci - Waning Sands",2,-181.1,4047.6,6.7,"Fin & Farm Bar",2,1793.9,-490.1,3.0,"Fishing Shacks",2,-4504.7,-4432.5,4.4,"Flavors Bar",2,-519.4,-142.2,2.6,"Flea Market BBQ Stand",2,-2826.9,741.3,3.7,
"Flea Market Fruit Stalls",2,-2799.2,689.6,3.8,"Fleeca - Downtown",2,-722.7,-179.6,3.1,"Fleeca - Key Lento",2,-2685.3,-6152.2,4.6,"Fleeca - Ocean Beach",2,1679.6,57.4,3.1,"Fleeca - Ocean Beach",2,1796.3,507.1,3.7,"Fleeca - Peacock Bay",2,-1263.5,-1698.5,4.1,
"Fleeca - Tequesta",2,-942.8,-1104.8,2.7,"Fleeca - VCIA",2,-1726.4,-487.0,4.7,"Fleeca - Washington Beach",2,1500.1,1811.9,6.0,"Flip Flop House",2,-2426.8,-5885.6,7.9,"Florence & Co.",2,-2792.4,4567.7,23.6,"Frank's Waffles",2,-1210.3,-1216.9,3.9,
"Freedom Tattoo",2,-6396.2,3626.3,8.0,"Fresco",2,-335.4,1734.6,3.0,"Fresh Mexican Food",2,-2835.2,564.4,3.9,"Frontier Mini Golf",2,-278.3,3736.3,8.6,"Full Plate Brasserie Bar",2,-1092.2,-1381.5,3.7,"Future Leonida Art Museum Bar",2,-161.9,618.3,2.9,
"Gabriel Wexler",2,1846.0,599.7,3.9,"Gadget Jim's Wholesale Electronics",2,-2839.4,770.8,3.7,"Galina Ballet Opera House Deli",2,-497.8,688.3,3.6,"Game Horde",2,-6360.0,3880.7,20.3,"Gator Shack",2,-5558.1,-1453.5,40.3,"Gellhorn Outfitters",2,-6746.8,4041.3,3.8,
"Gemini Tower Champagne Bar",2,-270.0,906.0,34.8,"Gibson Brothers Bank",2,-6933.6,269.8,15.0,"Gifts A GoGo",2,1688.6,1243.1,5.7,"Gino's Nitrogen Ice Cream",2,-990.5,-1020.3,2.6,"Glamis Hotel Rooftop Bar",2,-1071.2,-1316.7,3.8,"Globe Oil Food Center - Crosstown",2,-764.9,660.5,3.5,
"Globe Oil Food Center - Hamlet",2,-2823.2,-3420.6,4.5,"Golden Sands Poolside Bar",2,2094.2,1041.1,4.5,"Grand Majestic Gym",2,-1038.6,-1258.6,41.4,"Grand Majestic Lobby Bar",2,-1071.2,-1316.7,3.8,"Grassrivers Cafe & Deli",2,-2667.2,-4724.9,3.0,"Griffin Shooting Range",2,-2320.4,1240.5,15.4,
"Grill Seekers Bar & Grill",2,-6573.9,3759.6,7.4,"Grubbies",2,1742.8,-144.8,4.2,"Guns Aplenty!",2,-4836.1,-3368.3,4.0,"Hair By Clair",2,-6934.0,182.0,16.5,"Hamilton Hotel Rooftop Bar",2,1876.8,892.0,16.6,"Hamlet Pawn",2,-2546.2,-3623.8,10.1,
"Hamlet Police Impound",2,-2678.0,-3583.6,8.0,"Hamlet Thrift",2,-2612.8,-3591.5,9.8,"Hamlet Traders",2,-2573.5,-3050.8,11.9,"Hank's Waffles",2,-6190.0,4527.5,15.5,"Hard Cell",2,-2770.6,788.4,3.8,"Harrison Harbor Rooftop Bar",2,1382.7,241.4,68.0,
"Haymarket Champagne Bar",2,1267.6,593.9,95.8,"Health, Self & Happiness",2,-1320.7,2895.3,11.4,"Hernandez Produce",2,-2879.1,825.1,3.6,"High Tide Hotel Poolside Bar",2,1960.8,1855.7,6.1,"High Tide Hotel Restaurant",2,-1154.4,-1995.1,88.7,"High Tide Hotel Rooftop Bar",2,1964.3,1874.6,28.1,
"Hog Stars Garage",2,-2776.9,4067.6,22.7,"Hollow Earth Stall",2,-4766.0,2481.1,17.2,"Home Bar",2,-3146.4,4047.6,26.3,"Home Grown Produce",2,-1931.8,7133.9,32.8,"Homeslice - Downtown",2,-2780.4,744.2,4.5,"Homeslice - Ocean Beach",2,1415.9,1258.7,3.0,
"Homeslice - Ocean Beach",2,1733.8,1049.0,4.8,"Hoopla Construction",2,1950.5,1745.4,-0.1,"Hotel Bello Champagne Bar",2,-330.6,859.9,21.2,"Hotel Sapphire Lounge Bar",2,1670.8,1861.0,4.3,"Hotel Sapphire Poolside Bar",2,1738.1,1833.4,2.9,"Hotel Valetta Poolside Bar",2,1819.6,1591.2,5.8,
"Huck's Pump N Go",2,-5756.4,6617.2,15.2,"Hugo's Quick-Mart",2,-888.7,888.2,4.1,"Hyper Ink",2,-1372.0,402.9,2.5,"ICEGEM Diamonds & Watches",2,-622.1,-182.7,4.8,"Ice Cream Cafe",2,-339.9,3749.9,9.1,"Igigi Food & Wine",2,-330.6,859.9,21.2,
"Illegal Sneaker Trade",2,-1001.4,1488.9,5.5,"Inkomplete Tattoo Co.",2,-1185.0,1129.7,5.4,"Iron & Oak",2,-263.8,1838.9,3.5,"Island Gifts",2,-266.0,-44.3,3.0,"J'American Roots",2,-2849.2,695.8,3.8,"Jack of Hearts",2,-699.8,1193.3,3.6,
"Jack of Hearts Bar",2,-695.0,1204.2,3.6,"Jack of Hearts Bar",2,-691.4,1223.7,3.6,"Jackson Firearms",2,-1717.6,426.5,4.0,"Jackson's Tire Co.",2,-2818.0,4487.0,24.8,"Jacob's Tavern",2,-1102.5,6478.7,30.8,"Jagua Club Lounge",2,-209.4,449.1,15.0,
"Janet's Bakery",2,-6829.6,255.8,12.3,"Janjak's Garage",2,-1270.5,1205.5,5.5,"Janus Bar",2,1936.6,-267.8,12.9,"Jeb's Snack Bar",2,-2028.0,-5644.8,3.7,"Jetsam Arielle",2,559.3,-850.0,16.2,"Jetsam Iskra",2,-7385.2,-6196.9,10.1,
"Jeudy's Restaurant",2,-938.1,1553.4,4.2,"Jim's Mini Mart",2,-5145.0,-3186.4,4.3,"Joyeria Empeños",2,-1760.0,-2209.2,5.3,"Juice Hut - Ocean Beach",2,2134.2,-35.2,2.9,"Juice Stall",2,-5728.6,4241.7,26.3,"June Warehouse",2,-6499.6,3560.6,4.3,
"Kamar Devon Community Center",2,-1682.7,-1950.0,3.0,"Key Lento Candy",2,-2661.8,-6095.5,4.4,"Key Lento Kahuna",2,-2177.7,-5768.5,12.1,"Key Lento Police Impound",2,-2779.9,-6201.7,3.4,"Kingfishers Fishing Shacks",2,-4488.2,-4440.7,2.0,"Kingpin Bowling",2,-6388.3,3216.5,4.2,
"Knick Knack Paddle Shack",2,-268.7,-49.3,3.0,"Kowaachobee Cafe & Bar",2,-4135.3,1009.0,4.8,"Kowaachobee Hotel",2,-6867.1,2220.8,18.7,"Kowalski",2,-202.1,4058.3,6.8,"Kurt's Barber Shop",2,-2577.4,-3552.3,11.1,"LTD Food Mart - Capri",2,-6843.4,537.4,0.0,
"LTD Food Mart - Hamlet",2,-2588.6,-3051.0,11.3,"LTD Food Mart - Ocean Beach",2,1800.4,43.3,4.2,"LTD Food Mart - Ocean Beach",2,1611.4,122.6,3.7,"La Cabine",2,1983.5,1168.5,5.7,"La Cascara Motel",2,-6851.0,3949.6,5.7,"La Costa Poolside Bar",2,-7096.0,110.1,7.6,
"La Madre Cafeteria",2,-1212.3,694.2,4.2,"La Medusa",2,-3303.0,-6587.8,10.7,"La Parrilla Cubana",2,-1561.4,4379.6,25.8,"La Perle Trap House",2,-785.1,1703.8,4.8,"La Sombrilla - Ocean Beach",2,2124.2,315.5,7.8,"La Terraza Bar",2,-384.5,-561.6,26.5,
"La Vaca Sabrosa",2,-1210.7,27.3,1.0,"La Villette Poolside Bar",2,1948.0,2025.0,2.2,"La Villette Rooftop Bar",2,1574.4,2482.8,4.2,"LaDonna's Soul Food",2,-2941.2,-3259.6,9.2,"Larry's Lagoon",2,1844.8,1311.5,7.1,"Las Palomas Restaurant",2,-3244.5,4361.0,28.4,
"Layin' Ink",2,-2555.4,-3450.1,9.5,"Leaf Links Champagne Bar",2,753.5,2343.4,8.2,"Ledford Motorcycle Workshop",2,-5520.9,6951.8,6.0,"Lennie's Diner",2,-5173.8,6900.4,39.0,"Leonard County Sheriff Impound",2,146.1,4096.9,4.8,"Leonida Highway Patrol Impound",2,-2546.4,7919.4,26.1,
"Leonida Key Lento Mini Mart",2,-2804.8,-6301.0,5.1,"Leonida Point Champagne Bar",2,1983.5,1168.5,5.7,"Leonida State Prison",2,-4967.7,1738.1,27.0,"Leonida Truck Stop",2,-3271.6,-2961.4,8.8,"Leroy's",2,-3170.6,-6654.4,8.4,"Lickety Split",2,1549.8,1263.2,3.4,
"Liquor Store",2,-1300.2,-403.2,4.1,"Little Cuba Souvenir Store",2,-1212.0,16.7,7.7,"Lizzy's Glizzies",2,-17.1,98.2,2.9,"Lola's Cantina",2,-3198.0,4262.6,31.3,"Lombank - Bayside",2,-346.7,1613.9,3.0,"Lombank - Downtown",2,-585.5,-309.5,3.3,
"Lombank - Ocean Beach",2,1410.4,354.2,3.7,"Lombank - Ocean Beach",2,1655.3,32.9,3.2,"Lombank - Ocean Beach",2,1745.4,1317.1,3.9,"Lombank - Peacock Bay",2,-1317.5,-1802.9,4.0,"Lori Scott Hair & Beauty",2,-4953.1,-3356.4,6.1,"Los Bollos - Peacock Bay",2,-1221.4,-1812.4,3.9,
"Los Bollos - Tequesta",2,-1162.2,-1192.5,3.0,"Lost Mines Souvenirs",2,-6250.5,-690.5,10.8,"Lot6",2,-480.6,1789.6,3.2,"Lovemunch",2,-222.7,-71.4,3.3,"Lowballers Customs",2,-2243.8,287.4,4.7,"Lucciano's",2,1548.0,-183.1,3.7,
"Lucky Longhorn",2,-1604.0,-1947.5,4.0,"MID - Ocean Beach",2,1626.8,224.5,15.0,"MID - Ocean Beach",2,1779.7,1349.3,4.0,"MID - Waning Sands",2,-154.2,4027.5,5.6,"Maison Estaque Champagne Bar",2,1640.6,2382.1,4.5,"Mamma B's Homemade Wine",2,-2314.1,3808.7,25.6,
"Mamma Cita's Cafe - Downtown",2,-720.6,-205.0,3.0,"Mamma Cita's Cafe - Downtown",2,-529.2,-447.7,4.5,"Mamma Cita's Cafe - Ocean Beach",2,1682.6,1343.9,3.1,"Mamma Cita's Cafe - Tequesta",2,-936.7,-987.2,2.6,"Manatee Motel",2,-3016.7,-4114.4,3.0,"Manatee's Rest",2,-1900.8,-5500.1,3.3,
"Marbles - Ambrosia",2,-3087.3,4307.5,25.6,"Marbles - Downtown",2,-282.7,94.1,3.8,"Marbles - Key Lento",2,-1992.8,-5335.9,7.0,"Marbles - Salton",2,-1281.1,-808.2,4.4,"Marbles - West Vice-Dale County",2,-4411.6,241.3,11.2,"Mariana's Caféteria",2,-2595.8,-3180.4,10.9,
"Mariposa Bar",2,-2751.5,694.6,3.8,"Marshal's",2,1957.9,1340.6,4.5,"Marshland Burger Shack",2,-3585.9,-2911.1,2.7,"Martez Empeños",2,-1211.8,130.7,4.4,"Martez Empeños",2,-1208.6,128.6,0.9,"Marzoli Italian Cafe",2,1675.9,1322.2,3.0,
"Maximo Grill",2,-2553.4,-3368.2,9.3,"Merry Berry",2,1916.7,-499.7,4.6,"Mezzasega Espresso - Capri",2,-6798.5,371.9,9.5,"Mezzasega Espresso - Decor District",2,-344.7,2086.4,3.0,"Mezzasega Espresso - Ocean Beach",2,1592.9,1314.3,3.0,"Mezzasega Espresso - Tequesta",2,-899.0,-1087.4,7.7,
"Mezzasega Espresso - Waning Sands",2,-204.9,3975.6,6.2,"Mile Zero Air Station",2,-7160.4,-6921.7,4.1,"Milk King - Downtown",2,-203.5,-86.0,8.3,"Milk King - Ocean Beach",2,1630.1,302.8,3.0,"Milk King - Ocean Beach",2,1821.9,1348.6,4.0,"Milk King - Ocean Beach",2,1922.3,-175.1,2.5,
"Milk King - Peacock Bay",2,-1265.3,-1653.7,8.1,"Milk King - Waning Sands",2,-180.7,4007.2,5.7,"Mojito Mae's",2,421.1,-1959.1,5.6,"Monezza Heights Deck Bar",2,-183.9,-1220.9,17.0,"Mud Club Auto Repair",2,-3959.2,5004.6,18.4,"Mula de Los Mares",2,1122.3,-808.6,33.8,
"Muscle Sands",2,2016.1,403.8,3.2,"NINE1NINE",2,-667.6,471.5,3.2,"NINE1NINE Bar",2,-683.8,479.2,3.6,"NINE1NINE Bar",2,-679.9,489.1,7.6,"Nate's Bar",2,-4988.8,-3596.2,3.1,"Navio de Lixo",2,1474.4,-538.8,34.2,
"Neo Paloma Rooftop Bar",2,-892.6,-797.0,23.3,"Nifty Threads Island Wear",2,-2682.7,-6111.7,5.6,"Nola - Capri",2,-6892.0,273.0,17.6,"Nola - Decor District",2,-243.8,2176.3,3.0,"Nola - Ocean Beach",2,1666.9,1321.6,6.0,"Nola - Ocean Beach",2,1752.9,-143.6,4.0,
"Nola - Peacock Bay",2,-1303.4,-1634.4,8.2,"Nova Auto Junkyard",2,-2497.3,-3336.9,9.1,"Nova Auto Junkyard",2,-2491.5,-3372.6,9.0,"Ocean Bay Apartments Rooftop Bar",2,2073.2,967.6,55.7,"Ocean Beach Lab",2,1804.2,601.2,4.5,"Ocean Beach Liquor",2,1677.1,392.0,4.2,
"Ocean View Poolside Bar",2,1950.1,635.3,3.9,"Ocean View Rooftop Bar",2,1958.2,667.7,21.4,"Ocean View Rooftop Bar",2,2015.4,27.9,3.5,"Ocean West Poolside Bar",2,-777.6,474.6,4.4,"One Stop Liquor - Key Lento",2,-3083.4,-6527.3,5.2,"One Stop Liquor - Ocean Beach",2,1776.4,1394.0,4.1,
"One Stop Liquor - Ocean Beach",2,1776.8,1776.8,4.8,"One-Eyed Willie's Auto Shop",2,-1850.2,5649.4,28.7,"Onyx Salon",2,-165.2,2184.4,6.5,"Oomph!",2,1898.8,1620.5,5.5,"P. B. Luxury Condos",2,-1360.6,-2042.0,9.2,"Palmer Fishing Warehouse",2,-5379.0,-3148.0,3.2,
"Palmis Liquor",2,-1070.2,1265.4,6.0,"Paradise RV Park Bar",2,-4091.5,-3088.1,6.2,"Paradise Wines Vineyard Bar",2,-3351.4,5342.0,45.0,"Park Apts",2,-2662.0,-3179.8,10.3,"Park N Glow",2,-1778.2,-81.8,3.2,"Parlor Apartments",2,-1339.7,702.4,4.0,
"Pawn & Gun - Crosstown",2,-759.8,651.2,3.9,"Pawn & Gun - Port Gellhorn",2,-6346.8,3364.9,6.7,"Pawn City",2,-1453.1,-590.0,3.9,"Pawn Stash",2,-629.3,1657.0,5.6,"Pay 'n' Spray - Ambrosia",2,-2703.9,4013.3,24.8,"Pay 'n' Spray - Balsero",2,-1828.9,357.1,3.4,
"Pay 'n' Spray - Downtown",2,-632.4,-252.9,3.0,"Pay 'n' Spray - Grassrivers",2,-6302.8,-665.8,8.6,"Pay 'n' Spray - Grayson",2,-5746.9,6637.1,14.7,"Pay 'n' Spray - Hamlet",2,-2965.9,-3442.3,9.0,"Pay 'n' Spray - Key Lento",2,-2479.0,-6044.7,3.1,"Pay 'n' Spray - La Perle",2,-1134.3,1208.3,6.7,
"Pay 'n' Spray - Millport",2,-1077.5,6522.1,28.7,"Pay 'n' Spray - Ocean Beach",2,1823.7,917.3,3.9,"Pay 'n' Spray - Port Gellhorn",2,-6584.7,3905.2,0.0,"Pay 'n' Spray - Salton",2,-1572.7,-1630.2,3.7,"Pay 'n' Spray - Southwind",2,-6428.3,-6280.7,3.2,"Pay 'n' Spray - Stockyard",2,-443.7,1766.1,3.1,
"Pay 'n' Spray - Waning Sands",2,313.1,3752.3,10.0,"Pay 'n' Spray - Washington Beach",2,1488.3,2146.1,5.5,"Pay 'n' Spray - Watson Bay",2,-4980.5,-3443.7,4.5,"Pay 'n' Spray - Waxman Island",2,135.0,289.9,2.9,"Pay 'n' Spray - West Vice-Dale County",2,-4206.4,-264.9,11.1,"Payday Loans Store - Little Cuba",2,-1298.3,442.5,14.5,
"Payday Loans Store - Rockridge",2,-1150.8,1010.1,8.1,"Payday Loans Store - Southside",2,-1653.4,-2046.5,7.7,"Payline Loans 247",2,-2234.6,-3260.9,11.8,"Peacock",2,-305.3,171.1,4.5,"Peacock Bay Condos",2,-1127.5,-2036.0,7.0,"Peacock Bay North Rooftop Bar",2,-1154.4,-1995.1,88.7,
"Peacock Bay South Tower Rooftop Bar",2,-1130.1,-2059.1,89.8,"Pearl House Hair Salon",2,-6322.6,3284.8,5.5,"Peewees - Belville",2,-1372.7,2875.9,11.0,"Peewees - Downtown",2,-160.9,-66.8,4.4,"Peewees - Rockridge",2,-1337.9,527.6,1.9,"Peewees - Southside",2,-1655.9,-2370.0,5.8,
"Penthouse Gym",2,-3.7,-959.1,184.4,"Perkins Deli",2,-381.3,1537.2,2.9,"Phil's Ammu-Nation",2,-1792.8,-2462.6,5.8,"Pink Deck Bar",2,-682.8,471.5,7.6,"Pith Heads",2,-246.6,1800.1,3.1,"Pizza Pete",2,-601.4,679.6,2.9,
"Plantfaced Vegan Burgers",2,1497.3,856.0,4.9,"Platypus IV",2,-719.9,6925.8,34.3,"Plush",2,-915.1,-1037.0,7.7,"Po' Co Po'Boys",2,-6334.7,3493.5,7.0,"Podium Sports - Downtown",2,-315.1,117.4,8.4,"Podium Sports - Ocean Beach",2,1454.6,1294.1,3.2,
"Podium Sports - Ocean Beach",2,1620.0,213.6,9.0,"Podium Sports - Southside",2,-1737.5,-2416.9,10.4,"Podium Sports - Tequesta",2,-912.1,-997.2,2.7,"Podium Sports - Waning Sands",2,-279.7,3962.7,5.6,"Podreira",2,-7806.5,4217.4,10.1,"Pollo Diablo - Downtown",2,-217.0,-39.8,4.0,
"Pollo Diablo - Hamlet",2,-2349.0,-3264.9,11.5,"Pollo Diablo - Millport",2,-1388.4,6437.4,43.0,"Pollo Diablo - Ocean Beach",2,1641.4,275.7,3.7,"Pollo Diablo - VCIA",2,-1625.3,-493.6,4.0,"Pool Day",2,2015.4,1596.1,25.8,"Poppers Convenience Store",2,-4931.3,-3426.8,1.2,
"Poppin' Caps",2,-895.3,98.8,11.9,"Port Gellhorn Police Impound",2,-6246.4,3168.4,6.7,"Port VC Terminal",2,384.4,-387.8,5.0,"Positano Towers Champagne Bar",2,1836.4,-261.7,167.5,"Prestige Firearms",2,1674.7,1370.3,4.3,"Primo Electronics",2,-2825.3,740.3,3.7,
"Produce Stall",2,-5823.2,5279.1,68.5,"Produce Stall",2,-5728.6,4241.7,26.3,"Promenade Bistro",2,1733.5,549.1,3.0,"Queen's Cream",2,-5223.8,-3453.3,5.0,"Quick Buck - Hamlet",2,-2552.0,-3641.9,14.0,"Quick Buck - La Perle",2,-629.1,1644.7,5.8,
"Quick Picks Mini Mart",2,-793.9,-278.0,3.9,"Quickscope",2,-655.3,216.8,4.4,"RON Car Wash - Balsero",2,-2032.1,1146.6,6.4,"RON Car Wash - Bayside",2,-56.4,1933.8,3.1,"RON Car Wash - Salton",2,-1984.7,198.3,3.3,"RON Stop'N'Snack - Balsero",2,-2750.0,918.0,4.0,
"RON Stop'N'Snack - Balsero",2,-2067.7,1145.2,7.0,"RON Stop'N'Snack - Bayside",2,-76.2,1936.8,3.2,"RON Stop'N'Snack - Bayside",2,-69.1,1919.1,3.2,"RON Stop'N'Snack - Little Cuba",2,-1053.4,212.0,3.0,"RON Stop'N'Snack - Salton",2,-1979.5,176.8,3.4,"RON Stop'N'Snack - Southside",2,-1707.2,-1772.3,6.5,
"RON Stop'N'Snack - Washington Beach",2,1648.1,1729.6,3.9,"Ramon's Groceries",2,-2588.5,-3287.9,0.0,"Redshaw's General Store",2,-3151.6,6971.6,139.1,"Refreshments Stall",2,-5592.0,-1429.5,39.9,"Reggie's Family Soul Food",2,-1977.6,-2003.8,4.9,"Restaurant Santiago",2,-2780.4,744.2,4.5,
"Richardson Hunting Supplies",2,-5566.5,-1448.4,41.3,"Richardson Jewelry & Diamonds",2,-680.4,-100.3,4.8,"Rico Huxley Hotels Poolside Bar",2,-519.8,-580.7,54.9,"Rico Huxley Hotels Rooftop Bar",2,-578.2,-594.0,183.6,"Rico's Convenience Store",2,-1283.0,803.1,6.5,"Rideout Customs",2,-872.3,975.0,4.8,
"Righto Cash & Carry",2,-2755.9,-3363.6,6.1,"Rise and Roast",2,-6855.7,293.3,13.1,"Riverbank Waterside Bar",2,-1220.4,-120.2,2.1,"Robinsons Bakery",2,-300.2,2298.9,3.5,"Robusta Coffee House",2,1787.8,476.8,3.5,"Rococo Rich",2,1762.6,655.5,4.2,
"Rodgers Ranch & Shooting Range",2,-5967.8,4544.6,11.2,"Rogue Rag",2,-6859.1,297.4,12.6,"Romeo Cole Beachside Bar",2,2015.0,-54.4,2.8,"Romeo Cole Cocktail Hut",2,2018.4,-70.7,2.7,"Romeo Cole Ice Cream",2,1988.5,-88.4,2.9,"Romeo Cole Restaurant Bar",2,2012.8,-87.1,2.9,
"Rosita's Cuban Cafe",2,-1295.5,410.0,2.2,"Roval Jewelry",2,-333.5,2254.9,8.6,"Rustler's Grill",2,-3326.8,2910.2,9.9,"Rusty Willis Jr. Hunting Supplies",2,-3150.6,6956.7,139.8,"Safia Restaurant",2,-1061.5,144.5,3.0,"Sahara Arena",2,-355.3,424.1,3.7,
"Sahara Network Data",2,-6481.7,2728.8,12.1,"Salon Belle",2,-1304.4,816.0,7.2,"Salon Pérez",2,-1059.5,151.1,3.1,"Sara's Unisex Salon",2,-2566.8,-3402.4,12.9,"Sarena's Bargain Store",2,-6536.2,3608.6,5.8,"Scoop Daddy",2,1167.9,-1504.8,1.6,
"Sea Swell Gifts",2,-309.7,32.0,3.3,"Señorita Co.",2,-579.3,-235.7,3.4,"Shiners Leonida - Downtown",2,-280.2,51.0,2.8,"Shiners Leonida - Waning Sands",2,-322.1,3960.2,6.6,"Shiners Leonida - Waxman Island",2,275.4,512.1,4.3,"ShoreFront - Ambrosia",2,-2761.6,4373.2,26.0,
"ShoreFront - Downtown",2,-761.8,-228.4,3.0,"ShoreFront - Ocean Beach",2,1766.4,1144.7,3.8,"ShoreFront - Rockridge",2,-1354.7,801.4,4.6,"ShoreFront - Watson Bay",2,-5055.2,-3273.2,5.0,"Shrimp & Save",2,-2812.4,-6320.6,4.7,"Shrimp & Save",2,-2593.8,-3286.2,9.9,
"Simply Sound",2,-857.8,98.4,2.9,"Sinfrontera National Bank",2,-940.5,-1249.0,5.0,"Sipster",2,-331.6,2315.6,3.1,"Skala",2,-132.5,3963.2,5.7,"Skeeter's",2,-2604.0,-3889.5,2.7,"Skully's Pizza",2,-3773.5,4902.8,18.0,
"Slam Coffee Co.",2,-295.8,1796.9,3.3,"Slator Towing Inc",2,-1432.8,-1345.2,2.8,"Slinger - Decor District",2,-344.6,2097.7,4.8,"Slinger - Downtown",2,-767.8,-281.9,3.1,"Slinger - Ocean Beach",2,1672.6,1342.7,3.2,"Slinger - Peacock Bay",2,-1294.0,-1640.1,4.4,
"Slinger - Southside",2,-1756.3,-2421.7,10.4,"Slinger - Tequesta",2,-891.7,-1033.0,7.7,"Snappy's Meat Shack",2,-3572.6,-2824.9,4.5,"Southside Trap House",2,-1719.9,-2156.7,7.5,"Souvenir Shop",2,-2780.0,787.0,4.5,"Soy Boy Gelato",2,-257.5,1820.2,3.4,
"Spicy Mermaid Outdoor Bar",2,-475.1,-208.8,3.4,"Spin-Itch! - Downtown",2,-302.3,117.1,8.3,"Spin-Itch! - Tequesta",2,-1065.8,-1241.1,3.4,"Starboard Souvenirs",2,-311.9,2.9,3.3,"Starlet Motel",2,-5338.9,3504.7,67.0,"Stash House",2,-6367.7,4330.8,11.2,
"Stash House",2,-6359.2,4321.4,13.3,"Steamy Studios",2,-866.0,1648.7,5.6,"Stock 305",2,-342.9,1765.6,3.0,"Stockyard Speedshop",2,-250.4,1957.7,3.5,"Suburban",2,-548.4,-45.0,5.8,"Sugar Hook'd",2,-246.2,1840.8,3.4,
"Sugar Shack",2,-6850.3,162.4,12.6,"Sunrise RV Park",2,-3487.6,-4485.1,1.4,"Sunrise RV Park",2,-3478.9,-4494.4,3.0,"Sunshine Sally's",2,-307.9,-6.2,3.3,"Super Friki Inc.",2,-1239.3,286.4,1.0,"Swaffelaar",2,4705.3,-3719.1,26.8,
"Sweet Releaf",2,-6823.6,259.1,12.4,"Sweetbay Inn",2,-6794.7,144.0,15.9,"Taco Bomb - Belville",2,-1306.9,2540.9,11.2,"Taco Bomb - Gellhorn",2,-5248.1,3513.3,65.2,"Taco Bomb - Waning Sands",2,-17.8,4201.5,5.9,"Taco Bomb - West Kalaga",2,-4241.9,7171.4,65.8,
"Taco Jonudo",2,1734.7,1054.1,4.7,"Tactical Outlet Guns",2,-2018.4,2820.0,22.3,"Tamarro Bar",2,-1280.6,-1626.7,4.3,"Tantaroba",2,-7084.4,4622.3,10.6,"Tasty Temaki - Ocean Beach",2,1637.4,300.6,3.0,"Tasty Temaki - Tequesta",2,-911.7,-1074.5,2.7,
"Tasty Temaki - Waning Sands",2,-205.1,3998.7,5.9,"Tech Point - Ocean Beach",2,1446.6,1315.5,2.9,"Tech Point - Tequesta",2,-686.1,-838.5,3.2,"Telegraphe",2,-321.8,154.4,8.3,"Tequesta East Bar",2,-831.5,-1424.4,5.9,"Tequesta Guns & Ammo",2,-1178.6,-1194.6,3.9,
"Tequesta Tides Champagne Bar",2,-426.8,-837.5,43.5,"The Atoll",2,2085.1,1152.4,6.0,"The Baker's Rack",2,-546.6,52.5,3.0,"The Banana Hole",2,1934.6,487.8,7.3,"The Banana Hole Main Bar",2,-1130.1,-2059.1,89.8,"The Banana Hole Main Bar",2,1939.7,489.9,6.2,
"The Best Burgers",2,-4281.5,-336.4,12.1,"The Cheeky Mutineer",2,-2530.2,-5715.5,3.1,"The Cherry Popper",2,-4078.0,-2518.9,19.5,"The Chomp Stop",2,-3292.4,1457.1,5.3,"The Fitz-Gerald",2,1933.7,830.1,15.5,"The Fitz-Gerald Rooftop Bar",2,-1295.5,-1940.4,10.7,
"The Good Dough Bagel Co. - Downtown",2,-862.0,87.7,2.9,"The Good Dough Bagel Co. - Peacock Bay",2,-1305.4,-1612.5,9.4,"The Grain of Truth",2,1357.1,561.9,5.0,"The Hog House Bar",2,-5402.7,1153.9,68.6,"The Inked Mermaid",2,-2096.6,-5489.1,13.0,"The Jewelry Place",2,-2787.3,758.6,3.7,
"The Lock Box",2,-6822.7,249.0,15.1,"The Metro Snack Bar",2,-854.0,88.1,2.9,"The Pier Hotel Poolside Bar",2,-7115.8,6.4,6.7,"The Ripe Guys",2,-306.4,1796.9,3.1,"The Rusty Anchor",2,-2255.5,-5267.5,4.0,"The Rusty Anchor Outdoor Bar",2,-2258.6,-5264.9,4.3,
"The Salty Nut Shack",2,-5592.0,-1429.5,39.9,"The Salty Nut Shack",2,-2330.8,3789.1,28.1,"The Savannah Restaurant & Bar",2,465.6,213.1,2.7,"The Shores Poolside Bar",2,1993.4,878.6,46.0,"The Siren's Chest",2,-3177.8,-6659.3,4.0,"The Steel Drop",2,-1884.0,7996.5,2.9,
"The Sumerian Poolside Bar",2,2015.4,27.9,3.5,"The Sweetie Pie Cafe",2,-2732.9,4390.5,27.6,"The Thirsty Wolf",2,-2022.7,3899.5,34.8,"The Toss Spot - Capri",2,-6408.8,367.1,8.1,"The Vault",2,-786.7,489.8,2.8,"The Vault Bar",2,-777.6,474.6,4.4,
"The Vault Bar",2,-761.6,462.0,12.6,"The Wonder Whale",2,-2942.2,-6400.0,5.6,"The Wonder Whale Picnic Area",2,-2907.2,-6384.2,3.8,"This / That - Decor District",2,-233.5,2323.7,3.2,"This / That - Ocean Beach",2,1702.9,-145.0,3.6,"This / That - Ocean Beach",2,1733.0,580.8,3.3,
"This / That - Waning Sands",2,-240.4,3952.4,102.9,"Thongs of Praise",2,-2792.6,791.5,3.7,"Three Sheets Liquor",2,-2476.3,-5972.1,5.2,"Thrillbilly Mud Club BBQ Tent",2,-4092.1,4710.9,32.6,"Thrillbilly Mud Club BBQ Tent",2,-3769.7,4909.1,18.6,"Thrillbilly Mud Club Bar",2,-3870.3,4975.3,17.5,
"Thrillbilly Mud Club Drinks Tent",2,-3776.5,4914.1,19.0,"Thrillbilly Mud Club Merch Stall",2,-4774.5,4433.3,14.9,"Tides Bar",2,-507.6,-811.5,158.9,"Tiki Touchdown",2,-2472.1,-5650.4,3.0,"Timeless Peculiars",2,-4878.7,-3425.0,6.3,"Tipsy Palms Beach Bar",2,586.4,-2105.1,4.0,
"Tisha-Wocka Soul Food",2,-2772.2,687.8,3.8,"Torreri Bread - Downtown",2,-897.1,97.9,2.9,"Torreri Bread - Downtown",2,-340.1,231.5,3.3,"Torreri Bread - Ocean Beach",2,1413.7,1272.6,3.0,"Tropical Juice Stand",2,-1295.0,6393.2,38.7,"Tropik Haze",2,-1210.6,84.0,1.0,
"Trotman's Supermarket",2,-1124.6,6470.7,31.7,"Trouble & Strife",2,-1170.4,221.7,1.9,"Tucker's Citrus Farms",2,-3764.2,2955.0,30.2,"Tucker's Citrus Farms Cafe",2,-3735.6,2953.2,30.0,"Twa Ponya Tattoo",2,-1054.0,1393.8,4.6,"Two Wheel Fury Motorsports",2,-2072.0,-2109.1,4.0,
"Uncle Jack's Liquor - Bayside",2,-398.9,1262.2,3.8,"Uncle Jack's Liquor - Port Gellhorn",2,-6373.6,3860.9,18.5,"Uncle Jack's Liquor - Tequesta",2,-819.8,-973.2,2.5,"Under The Bun",2,-2638.7,-4666.4,2.9,"Urban Edge Food Counter",2,1499.5,1346.3,4.2,"Urban Edge Food Counter",2,1503.1,345.5,4.4,
"Urban Legendz",2,-644.7,1174.1,3.2,"VIVI'S Vegan Deli & Bakery",2,-6882.4,183.4,17.4,"VYB",2,1939.3,1155.7,5.1,"VYB Bar",2,1999.8,1159.0,5.7,"Valentín's Cuban Cuisine",2,-2543.0,-3443.4,9.6,"Venus Fitness",2,1600.3,367.7,5.2,
"Vesper Rooftop Bar",2,-1028.0,-1014.2,36.5,"Vespucci Mansion",2,489.2,1212.5,3.0,"Vetiver Minimarket",2,-1007.7,1540.9,5.4,"Vice Auto Customs",2,-1611.9,390.0,6.8,"Vice Beach Police Impound",2,1344.9,2573.6,3.2,"Vice Beach Police Impound",2,1464.0,381.6,2.8,
"Vice City Firearms",2,-1358.9,-598.5,3.7,"Vice City Firearms",2,-1365.1,-597.1,4.3,"Vice City Gun & Pawn",2,-1251.5,641.9,4.0,"Vice City Pawn",2,-669.3,1173.8,4.1,"Vice City Police Impound",2,-1253.7,-1382.9,3.0,"Vice City Wireless",2,-2767.0,698.1,3.8,
"Vice Rowing Club Bar",2,707.2,-1790.3,7.4,"Vice Seven Condominiums Bar",2,-1028.0,-1014.2,36.5,"Vice Seven Condominiums Gym",2,-1016.4,-996.7,36.5,"Vice Style",2,-307.0,4.6,3.3,"Vice Vinyl",2,-398.7,1686.5,10.3,"Vice-Dale Police Impound",2,-743.0,719.2,6.2,
"Victoria Lee Jeweler",2,-6860.0,228.9,14.0,"Volcano Coffee Co. - Capri",2,-6959.8,460.9,7.7,"Volcano Coffee Co. - Downtown",2,-500.6,-205.3,3.1,"Volcano Coffee Co. - Salton",2,-1519.2,-194.0,19.8,"Voodoo Tiki",2,-1267.2,-1631.6,8.7,"Vortex & Percy's General Store",2,-3267.1,4253.5,31.1,
"WHS - Downtown",2,-564.8,-64.9,3.1,"WHS - Downtown",2,-316.7,243.3,8.4,"WHS - Little Cuba",2,-1185.9,57.7,1.0,"WHS - Ocean Beach",2,1572.5,1224.9,3.6,"WHS - Port Gellhorn",2,-6361.0,3890.1,17.7,"Washed Ashore Souvenirs",2,-214.0,-68.8,3.4,
"Wasteland Off-Road",2,-6291.9,4226.6,24.0,"Watering Hole Coffee",2,-4486.4,108.7,11.2,"Watson Bay Safehouse",2,-4581.0,-2933.0,0.0,"Waves",2,1845.3,1348.7,10.5,"Wells Rosa",2,-1266.2,-1771.8,4.8,"Whisler Motorsport",2,-6407.6,2615.1,17.1,
"White Sand Jewelry Pawn",2,-1160.8,1109.4,7.3,"Wildland Zoo Beach Bar",2,105.7,583.3,3.1,"Wine Stand",2,-5744.9,4245.6,25.9,"Woodhatch",2,-6761.5,-96.2,8.6,"X Hotel Champagne Bar",2,-1766.4,-474.7,38.5,"XYZ Market",2,-780.9,986.6,3.9,
"Xero Car Wash - La Perle",2,-595.9,1885.5,3.1,"Xero Car Wash - Southside",2,-1705.2,-2176.8,5.7,"Xero Food Mart - Ambrosia",2,-2659.5,4158.6,24.3,"Xero Food Mart - Belville",2,-1423.5,2523.3,16.3,"Xero Food Mart - Buckskin Swamp",2,-3634.5,750.9,2.9,"Xero Food Mart - Buckskin Swamp",2,-3560.0,834.5,7.1,
"Xero Food Mart - Capri",2,-6536.3,-183.8,8.4,"Xero Food Mart - Crosstown",2,-700.7,1156.1,2.4,"Xero Food Mart - Grassrivers",2,-6228.1,-778.8,7.7,"Xero Food Mart - Grassrivers",2,-4098.2,-2360.0,27.4,"Xero Food Mart - La Perle",2,-622.1,1918.2,3.9,"Xero Food Mart - Millport",2,-700.7,1156.1,2.4,
"Xero Food Mart - Rockridge",2,-1289.3,996.1,4.5,"Xero Food Mart - Salton",2,-1571.9,-88.5,3.3,"Xero Food Mart - South Kelly County",2,-5332.2,1097.7,57.5,"Xero Food Mart - Southside",2,-1674.1,-2186.9,5.1,"Xero Food Mart - Southwind",2,-6378.6,-6396.6,3.7,"Xero Food Mart - Tequesta",2,-1108.6,-888.3,2.7,
"Xero Food Mart - Waning Sands",2,159.2,4040.7,3.6,"Y Hotel Fitness Club",2,1890.6,1601.2,5.3,"Y Hotel Indoor Bar",2,1991.7,1584.3,4.5,"Y Hotel Outdoor Bar",2,2061.3,1608.3,4.7,"Yard Wrestling Ring",2,-3837.4,-4953.7,2.9,"Yuma Taco",2,1754.8,749.5,3.2,
"Zaffre Poolside Bar",2,1833.1,2094.1,5.9,"Zak's Liquor",2,-752.7,1783.2,5.3,"Zekes Gadgets",2,-2586.4,-3171.8,9.1,"Zenith",2,-821.0,-564.0,4.0,"Zenith at the Y Hotel",2,1899.5,1597.5,10.7,"Zenon's Pawn Shop",2,-1125.1,1315.3,5.7,
"Zenon's Pawn Shop",2,-1125.0,1324.3,6.3,"Zotico's",2,-2838.0,830.5,3.6,"¡Superprecios! Market",2,1800.4,43.3,4.2,"247",3,-6357.0,3531.6,7.1,"247",3,-4484.3,231.0,10.5,"247",3,-4042.2,7178.8,65.9,
"247",3,-2232.5,-3188.1,10.1,"247",3,-2005.4,-5353.8,8.0,"247",3,-1798.2,2701.9,18.9,"247",3,-896.8,104.7,12.9,"247",3,-431.3,1629.8,3.9,"247",3,-305.4,4236.7,5.4,
"247",3,1807.2,313.5,4.0,"247 - West Kalaga",3,-4038.9,7182.9,65.6,"247 Gas - Belville",3,-1825.8,2707.3,20.5,"247 Gas - Belville",3,-321.3,4232.3,6.0,"247 Gas - Emerald Springs",3,-3357.0,2797.6,12.9,"247 Gas - Key Lento",3,-2015.7,-5346.5,7.0,
"247 Gas - Millport",3,-1426.3,6359.4,98.9,"247 Gas - West Kalaga",3,-4049.1,7184.3,65.6,"247 Gas - West Vice-Dale County",3,-4488.6,224.2,12.6,"247 Gas Station",3,-3371.2,2815.2,12.8,"247 Gas Station",3,-1426.3,6359.4,41.4,"2853 VCIA Building",3,-1715.8,-1020.1,2.8,
"3rd Eye Psychic",3,-5609.0,6784.6,15.9,"524 Offices",3,1541.0,1761.6,5.1,"A&L Surf Mart",3,1942.3,1310.8,4.8,"A. C. Refinery",3,-2994.9,3407.5,15.9,"A. C. Warehouse",3,-2892.5,3722.2,18.0,"A. W. Condos",3,1483.2,1173.2,16.6,
"Abandoned Barn",3,-2206.0,6019.7,71.5,"Abandoned Cabin",3,-3568.9,-4086.5,2.9,"Abandoned Garage",3,-2947.1,-1695.6,3.1,"Abandoned Hangar",3,-2749.3,-4258.4,2.2,"Abandoned Shed",3,-4005.6,8295.1,52.5,"Abandoned Site",3,-2652.1,-4174.6,2.6,
"Abismo Key State Park",3,-4804.9,-7302.8,4.0,"Acai Dreams",3,1968.7,-293.7,132.9,"Accessories",3,-4171.1,4722.7,25.5,"Advanced Skunk Apeonomics",3,-3171.5,-5206.2,1.8,"Aerial Application",3,-4006.8,4125.6,38.9,"Aerials",3,-4111.3,4703.0,32.3,
"Aguilar Apts",3,-1383.3,-448.3,4.5,"Aichi",3,1470.9,2609.4,4.6,"Air Time Stunt Run",3,-4005.7,4906.2,24.6,"Ajax Gym",3,1407.9,1776.2,7.4,"Albany Hotel",3,1928.7,1820.9,7.5,"Alderney Joe's",3,-422.5,867.8,5.2,
"Alderney Joe's",3,-298.6,162.9,9.2,"Alderney Joe's",3,-205.6,4015.3,6.8,"Allapattah Apts",3,-1421.1,799.3,4.6,"Alpha Gas - Belville",3,-797.6,2942.1,7.6,"Alpha Gas - Gellhorn",3,-5294.7,3565.4,65.9,"Alpha Gas - Gellhorn",3,-4488.6,224.2,12.6,
"Alpha Gas Station",3,-5281.3,3579.4,65.3,"Alpha Gas Station",3,-793.7,2937.9,8.5,"Alpha Sports",3,-666.2,-282.0,2.8,"Alpha Sports",3,-154.3,3953.7,6.8,"Alpha Sports",3,1587.3,240.4,17.7,"Alpha Sports",3,1718.0,-145.1,4.0,
"Alpha Sports",3,1726.1,1181.1,5.1,"Alpha Sports",3,1815.0,1314.5,4.0,"Alpha Tower",3,12.2,2336.5,3.7,"Ambrosia Farms",3,-3757.0,4214.1,48.8,"Ambrosia Grain",3,-3694.7,4257.6,48.2,"Ambrosia Raceway Park",3,-2978.9,4638.7,25.7,
"Anderson Murphy",3,-1915.9,-3423.9,3.5,"Andrews Antiques",3,-6845.7,189.4,13.1,"Angler's Retreat",3,-1957.9,7046.2,45.3,"Anglin Courthouse",3,-709.0,800.6,101.9,"Annabelle Hotel",3,1772.4,-201.4,8.7,"Antiqui-Tease",3,-4902.2,-3402.3,3.2,
"Apollo Aggregates",3,-1843.2,-2892.5,5.0,"Aqua Stadium",3,597.2,-1856.6,2.3,"Aralia Court",3,-1417.0,-1952.6,5.7,"Arcadia Towers",3,-624.0,71.5,3.0,"Arcadia Towers",3,-566.1,153.8,3.0,"Archipelago Apts",3,-454.8,1177.3,3.4,
"Ardler House",3,1438.6,2111.1,5.0,"Arrow Gas - Belville",3,-781.3,2837.6,8.3,"Arrow Gas - Decor District",3,-24.2,2220.0,2.1,"Arrow Gas - Hamlet",3,-2361.4,-3480.9,7.1,"Arrow Gas - La Perle",3,-985.0,1598.7,3.7,"Arrow Gas - Port Gellhorn",3,-6342.6,3516.9,8.6,
"Arrow Gas - VCIA",3,-1592.0,-666.2,2.9,"Arrow Gas - Waning Sands",3,-321.3,4232.3,6.0,"Arrow Gasoline",3,-8463.5,1992.3,2.7,"Asian Fusion",3,-6324.9,3294.2,5.4,"Augie's Accounting",3,-1051.0,756.2,4.9,"August Lamar",3,-6852.6,113.6,12.2,
"Aunt Zola's",3,-941.2,1307.3,4.0,"Aurum Condos",3,-658.3,-822.2,4.6,"Autograph Aviation",3,-2707.4,-56.4,4.1,"Autograph Aviation",3,-2608.3,-77.8,4.2,"Autograph Aviation",3,-2494.9,-108.1,4.3,"Avery Allen & Co.",3,-4403.2,5593.9,110.0,
"Avery Allen & Co.",3,-4353.6,5629.6,109.7,"Avery Pawn",3,-6367.5,3847.2,17.9,"B. E. Warehouse",3,-2595.9,1396.5,8.7,"BAWSAQ",3,-744.0,-1013.8,186.0,"Badger Data Center",3,-759.6,436.6,2.9,"Badger R&D Office",3,-2647.5,-6033.6,3.6,
"Balsero Lab",3,-1976.6,834.9,3.1,"Bam1 Condos",3,-647.6,-553.8,3.3,"Banner Hotel & Spa",3,-734.6,-461.9,3.7,"Barbershop",3,-6336.4,3281.0,5.8,"Barbershop",3,-5249.6,3516.4,65.5,"Barbershop",3,-4952.9,-3355.3,4.0,
"Barbershop",3,-3089.2,-6606.4,4.0,"Barbershop",3,-2798.7,-6295.1,5.7,"Barbershop",3,-2775.7,4334.5,23.5,"Barbershop",3,-2577.4,-3552.1,9.5,"Barbershop",3,-1058.5,150.7,3.4,"Barbershop",3,-630.6,1191.1,3.2,
"Barbershop",3,-297.9,1805.6,3.8,"Barbershop",3,1640.8,286.3,3.5,"Bayou",3,-1195.2,-1715.1,4.6,"Bayside Lofts Condos",3,-383.7,1343.2,5.4,"Beach Rose Apts",3,1304.3,908.4,8.9,"Belville Electronics",3,-1311.5,2896.2,11.4,
"Benson Rentals",3,-5702.0,6787.6,7.9,"Best Priced Electrics",3,-938.3,1647.0,5.3,"Beta Audio",3,1789.3,1317.8,4.0,"Big Day Motel",3,-2806.3,4514.1,24.3,"Big House Storage",3,-616.0,740.7,3.3,"Big Shots",3,-2315.1,-3403.3,9.4,
"Billie's Gift Shop",3,-2388.5,-5858.5,4.0,"Black Eagle",3,-2569.1,1375.3,8.7,"Black Spot Tattoo",3,1797.7,968.2,4.1,"Blazed Burgers",3,-220.0,451.4,11.4,"Blend Coffee",3,-1250.1,-1620.7,8.1,"Blessed Market",3,-1091.9,1203.9,5.5,
"Blue Hamlet",3,1677.6,1121.8,6.0,"Blue Pearl's Rest",3,-4164.0,-4376.8,2.5,"Boardwalk Hotel",3,1915.8,574.8,3.5,"Boat House",3,-6002.8,-2447.2,2.2,"Boone Speedway",3,-3178.5,-3364.0,10.6,"Boone Speedway",3,-3165.1,-3465.4,8.6,
"Break Inn",3,-460.0,323.4,3.1,"Breakwater Yard",3,-5245.9,-3005.7,3.3,"Brewtiful Coffee Co",3,-6807.6,197.2,13.9,"Brewtiful Coffee Co",3,-298.6,155.4,9.7,"Brian's Marina",3,-2519.2,-5888.1,3.7,"Brilliant Cuts",3,-1222.4,2896.3,11.4,
"Brock's Antiques",3,-375.8,2255.3,3.3,"Broken Oak Ranch",3,-1700.0,5923.5,52.3,"Brooks Boatworks",3,-6561.4,4276.1,3.6,"Buck's Pawn Shop",3,-6421.3,3061.4,5.8,"BuckMe",3,-6622.4,-127.7,8.7,"Buddy's Auto Scrap",3,-2502.0,606.8,4.0,
"Buddy...?",3,-4006.8,4125.6,38.9,"Bump & Grind",3,-1379.1,798.9,6.0,"Bunch Farms",3,-4003.5,5715.3,90.6,"Burger Shot",3,1714.7,178.3,3.2,"Burger Shot Counter",3,-281.4,171.0,4.3,"Burger Shot Counter",3,1595.2,293.1,3.2,
"Básica Living",3,1799.7,73.4,4.8,"C. Palms Condos",3,1576.6,2481.4,2.9,"C. S. Shipping Co.",3,-1509.8,730.0,4.4,"C.H.O. Appliances",3,-2642.4,4085.9,23.9,"CBA Independent",3,-855.9,-93.6,4.7,"Calder House",3,1840.2,347.1,3.9,
"Caliber Jewelry",3,1536.5,2091.5,6.5,"Calique",3,1903.0,811.1,4.1,"Callus",3,-6937.7,326.7,12.1,"Callus",3,-234.4,4036.8,6.8,"Callus",3,-212.8,2240.1,3.3,"Callus",3,1438.0,1292.5,3.3,
"Callus",3,1764.5,635.2,9.1,"Calypso Ave",3,-1041.9,1591.9,4.7,"Calypso Yacht",3,1286.7,-24.8,2.4,"Caminos Associates",3,-2591.6,-3175.5,10.0,"Camp Moonflower",3,-4205.1,1920.3,12.5,"Cane Grocery",3,-2796.6,4371.7,23.2,
"Cappo Appliances",3,-648.6,1311.2,2.8,"Capri Classic",3,-6637.5,-148.6,11.1,"Capri Country Club",3,-7228.5,165.6,6.8,"Car Rental",3,-1610.9,385.4,4.1,"Car Showroom",3,-1719.9,240.3,-78.0,"Car Wash",3,-3160.0,-3480.1,10.0,
"Car Wash",3,-1986.8,196.8,4.4,"Car Wash",3,-1778.9,-84.7,4.3,"Car Wash",3,-1697.5,-2164.3,6.9,"Car Wash",3,-597.4,1887.2,4.2,"Caribbean Cuisine",3,-1376.3,439.4,2.4,"Carter Mining Co.",3,-3875.4,8589.9,6.2,
"Caruso Quay",3,-6680.7,600.3,2.5,"Cash Flow Loans",3,-6402.7,3912.9,17.8,"Cecilia's Mansion",3,-1417.3,3367.7,33.7,"Cell Tower",3,-5244.7,5572.0,204.2,"Cellerica Center",3,-1294.6,2700.0,11.2,"Chacey's",3,-2318.5,170.9,3.6,
"Chacey's",3,-1768.4,-2494.6,5.1,"Chacey's Counter",3,-282.4,282.3,3.3,"Chacey's Counter",3,1590.8,298.5,3.2,"Charleston Hotel",3,1951.6,862.1,5.0,"Chatfield Storage",3,133.6,332.1,3.3,"Chez Lovelie",3,-1252.1,1186.3,5.1,
"Chido!",3,-255.5,1784.6,3.5,"Chido!",3,1647.9,1339.4,3.2,"Chopper Mod Shop",3,-6427.5,-6280.6,3.5,"Circles of Hell House",3,-6337.2,4373.2,12.1,"Clear Skies",3,-6329.2,-6592.0,1.7,"Close Surveillance",3,1820.0,804.5,4.1,
"Clothes Store",3,-1013.3,1492.0,4.7,"Clothes Store",3,-891.2,-1032.5,7.8,"Clothes Store",3,1672.7,1344.1,3.4,"Coming Home",3,-2778.0,-3031.6,10.6,"Community Center",3,-1668.3,-1950.5,5.1,"Compass Marine",3,-1165.0,-596.9,3.6,
"Condatis",3,1610.5,-166.9,4.9,"Construction Site",3,53.7,2090.8,3.9,"Convenience Store",3,-6324.2,3284.6,5.7,"Convenience Store",3,-2675.1,-6113.7,4.9,"Convenience Store",3,-676.8,1231.5,2.9,"Cooper Shipping",3,-1978.1,778.9,3.3,
"Corked Wine Bank",3,1733.0,1013.0,4.9,"Cospace",3,-759.1,-178.0,3.1,"Cougar's Cave",3,-3344.6,856.5,7.0,"Cpt. O'Malley Marina",3,-2390.4,3957.0,23.5,"Cpt. O'Malley Marina",3,-2300.5,3911.4,23.5,"Cpt. Starlings Barber",3,-2776.0,4334.4,23.2,
"Creaking Pine Cabin",3,-1983.4,6990.9,57.6,"Criminal Compound",3,-1435.6,-1346.0,15.0,"Criminal Compound",3,107.8,351.1,7.5,"Cross My Heart",3,-747.9,939.2,3.0,"Crosstown Traffic",3,-1076.3,1579.1,3.6,"D. B. Condos",3,-615.4,-1359.9,3.5,
"DTH Depot",3,-7528.9,4630.5,6.7,"DTH Depot",3,-1848.3,-1080.1,4.5,"Dankworth & Sons",3,-755.8,-1097.1,5.1,"Delights",3,-5281.3,3580.4,65.5,"Delights Cabaret",3,-6361.2,3588.4,7.8,"Dept. Of Corrections",3,-2775.4,-2902.2,13.1,
"Dessert Shop",3,-3020.6,3958.0,25.4,"Dessert Shop",3,-989.7,-1018.7,2.8,"Dessert Shop",3,1551.5,1263.6,3.9,"Dessert Shop",3,1822.4,1349.7,4.4,"Destination",3,-7667.1,3214.8,2.9,"Destroyed Warehouse",3,-3521.1,-4502.1,2.9,
"Diablo Roofing",3,-1389.2,-384.1,3.6,"Dirt Merchants",3,-6403.2,2788.0,11.0,"Dirt Racing",3,-1.9,4217.8,5.0,"Dirt Racing",3,1593.9,292.1,3.7,"Discount Liquors",3,-1984.3,-2158.3,5.1,"Dive Supplies",3,-1146.3,-687.6,3.4,
"Dock Coal Co.",3,-3499.4,7599.4,73.2,"Dock Security Office",3,-868.4,6826.2,6.7,"Doigt d'Or",3,1941.6,1154.5,5.3,"Doigt d'Or",3,2033.2,1134.9,28.2,"Dollar Domain",3,-6595.3,3601.6,5.6,"Dolos Exotic Rental",3,-766.9,882.2,3.6,
"Dome Depot",3,-4873.4,-1683.7,23.6,"Domestic Timbers",3,-1818.0,439.0,3.6,"Donnie's Trailer",3,-647.6,1913.8,3.3,"Down Town Pawn",3,-769.6,901.5,12.0,"Dr Froogal",3,-380.7,1808.0,3.3,"Drag Trial",3,-3704.4,4998.4,16.2,
"Drip Drops",3,-1015.2,1491.4,5.7,"Driscoll Tower",3,-710.2,-178.3,3.4,"Drone Racing",3,-4394.2,227.9,11.2,"Dunk's Trailer",3,-6432.3,3699.0,9.0,"Dutch Courage",3,-652.2,1213.9,3.1,"Eager Beaver",3,-6333.1,2749.3,12.5,
"Eager Beaver",3,-2570.1,-3680.9,8.1,"Eager Beaver Gas",3,-6330.9,2775.2,10.8,"Easy Inn",3,-6105.1,4371.6,17.0,"Edin 99 Dollar Store",3,-1189.2,683.1,4.3,"Effluvia",3,1470.9,1351.8,43.3,"El Lado Soleado",3,-1141.0,224.9,4.0,
"Electronics Store",3,-6362.9,3878.6,17.9,"Electronics Store",3,-3488.9,-4487.2,8.4,"Electronics Store",3,-1241.5,286.7,1.3,"Electronics Store",3,-937.2,1646.0,5.5,"Electronics Store",3,-771.5,-281.9,3.3,"Electronics Store",3,-735.4,888.6,3.8,
"Electronics Store",3,-686.5,-837.3,3.5,"Electronics Store",3,1446.6,1316.4,3.2,"Electronics Store",3,1575.4,514.4,3.8,"Electronics Store",3,1767.4,906.3,4.5,"Elm Row Treatment",3,-351.4,-2648.2,3.8,"Emerald",3,1731.9,1059.0,5.0,
"Emerald Springs Country Store Gas",3,-3986.7,2123.4,7.2,"Emerald Springs Store",3,-3993.4,2124.1,6.1,"Emerald Sweets",3,-4036.3,2661.5,9.6,"Emilio's Auto Center",3,-1095.4,733.0,4.7,"Endzone",3,-167.5,-99.7,4.6,"Endzone",3,1577.8,217.9,17.4,
"Endzone",3,1729.6,430.7,3.5,"Endzone",3,1879.5,1369.7,4.3,"Eris",3,-183.8,405.6,7.7,"Ernesto's Pawn Shop",3,-1661.8,-2082.9,5.2,"Eternity Apts",3,-1179.2,-1437.9,3.5,"Euroform Automotive",3,-1166.3,-135.3,2.0,
"Evergreen Cabin",3,-1880.7,7020.8,54.8,"Extras",3,-4111.3,4703.0,32.3,"FUPO Auto Parts",3,-1374.3,-1230.8,3.7,"Farmacia Tu Salud",3,-1201.7,-38.8,1.4,"Farmfix",3,-1193.4,3734.9,35.6,"Father Scrumpy's",3,-6134.1,5277.6,28.9,
"Fenestra Plaza",3,-623.1,-945.0,5.1,"Ferruccio Tucci",3,-6934.8,367.9,10.4,"Ferruccio Tucci",3,-251.3,2211.2,3.4,"Ferruccio Tucci",3,-180.8,4047.4,6.8,"Ferruccio Tucci",3,1585.1,1311.3,3.1,"Ferruccio Tucci",3,1856.4,689.0,4.8,
"Final Chapter",3,-1610.9,385.4,4.1,"Final Chapter",3,-1277.9,1208.4,6.5,"Final Chapter Compound",3,-3020.6,3958.0,25.4,"Final Chapter Compound",3,-2029.1,3909.9,27.5,"Fircroft Capital",3,-1103.9,-1206.1,5.1,"Fire Station 35",3,551.4,-578.1,5.9,
"Fire Station 9",3,-800.8,1746.1,5.9,"Firewatch Tower",3,-4253.1,6546.5,279.9,"First Pointe",3,1365.3,1379.8,3.3,"Fleeca Bank",3,-2687.9,-6150.7,5.0,"Fleeca Bank",3,-1726.9,-487.6,4.7,"Fleeca Bank",3,-1264.0,-1696.2,4.1,
"Fleeca Bank",3,-941.9,-1102.5,2.6,"Fleeca Bank",3,-722.3,-176.6,5.1,"Fleeca Bank",3,1500.1,1811.4,6.1,"Fleeca Bank",3,1679.4,56.9,3.3,"Fleeca Bank",3,1796.4,506.7,3.8,"Florence & Co",3,-2790.8,4568.6,25.0,
"Flying Whale",3,-6557.1,-439.0,2.4,"Food Court",3,-193.1,3994.7,6.8,"Forbes Marine",3,386.1,3145.0,2.4,"Forest Fern Cabin",3,-1926.4,6998.9,57.1,"Formal Clothes Store",3,1510.8,2053.2,5.9,"Frank's Freight",3,-1586.5,637.0,4.4,
"Frank's Waffles",3,-1210.6,-1228.1,4.3,"Free Fire Range",3,-2296.8,1234.6,6.3,"Fresco",3,-341.9,1711.7,3.5,"Fumigation House",3,-6561.7,-46.8,7.9,"Gabriella",3,-6500.6,-4390.1,34.5,"Galina Opera House",3,-491.7,700.7,4.2,
"Gang Hideout",3,-2820.4,719.5,5.1,"Gang Hideout",3,-1133.0,395.1,8.0,"Gang Hideout",3,-821.3,-972.0,3.0,"Garage",3,-4978.8,2402.0,27.5,"Gas & General Store",3,-2939.1,-4127.2,2.7,"Gas Station",3,-7667.1,3214.8,2.9,
"Gas Station",3,-6850.5,162.4,13.2,"Gas Station",3,-6690.1,2328.1,18.7,"Gas Station",3,-6593.1,3577.3,5.5,"Gas Station",3,-6422.9,2604.5,19.3,"Gas Station",3,-6409.7,3217.5,26.5,"Gas Station",3,-6333.1,2736.3,12.5,
"Gas Station",3,-6303.1,-666.2,8.5,"Gas Station",3,-5518.4,6948.7,5.5,"Gas Station",3,-5294.7,3565.4,65.9,"Gas Station",3,-5231.5,3528.5,65.2,"Gas Station",3,-4820.3,4348.9,22.3,"Gas Station",3,-4394.2,227.9,11.2,
"Gas Station",3,-4193.2,-3612.6,-7.5,"Gas Station",3,-3880.6,705.8,5.1,"Gas Station",3,-3847.4,-5810.9,-120.0,"Gas Station",3,-3558.3,818.6,5.0,"Gas Station",3,-3266.9,4252.0,30.9,"Gas Station",3,-2962.3,-3442.2,9.9,
"Gas Station",3,-2818.0,4487.0,24.8,"Gas Station",3,-2781.5,785.8,4.2,"Gas Station",3,-2671.6,4151.4,25.2,"Gas Station",3,-2348.3,-3481.9,10.1,"Gas Station",3,-1828.3,358.4,4.0,"Gas Station",3,-1825.8,2707.3,20.5,
"Gas Station",3,-1678.5,-2191.1,6.1,"Gas Station",3,-1572.0,-1631.7,4.5,"Gas Station",3,-1426.9,2496.7,15.9,"Gas Station",3,-1336.2,-421.8,7.7,"Gas Station",3,-1213.7,84.1,1.4,"Gas Station",3,-1134.4,1209.2,6.0,
"Gas Station",3,-1056.3,203.9,4.6,"Gas Station",3,-1042.2,1633.3,5.0,"Gas Station",3,-881.9,884.4,3.3,"Gas Station",3,-632.0,-253.6,3.7,"Gas Station",3,-487.2,1212.2,3.0,"Gas Station",3,-443.8,1744.8,3.9,
"Gas Station",3,-67.3,1917.5,3.7,"Gas Station",3,1416.5,1747.3,14.1,"Gas Station",3,1626.3,132.7,2.2,"Gator Shack",3,-5554.6,-1445.7,41.5,"Gellhorn Drive-In",3,-6536.8,3975.8,9.6,"Gellhorn's Missing Tourists",3,-6421.8,3355.5,4.4,
"Gemini Tower",3,-344.5,945.0,3.0,"Genoa Cargo",3,-1719.8,765.4,4.8,"Gino's Ice Cream",3,-989.8,-1019.0,2.6,"Globe Oil",3,-4450.2,-3748.6,10.9,"Globe Oil",3,-2817.2,-3421.6,4.0,"Globe Oil",3,-762.6,663.0,2.0,
"Globe Oil + Hucks",3,-5759.8,6615.9,14.9,"Globe Oil + Randy's",3,-4846.2,-3381.5,6.0,"Globe Oil Gas - Crosstown",3,-755.5,669.5,4.8,"Globe Oil Gas - Grayson",3,-5765.9,6619.7,16.1,"Globe Oil Gas - Hamlet",3,-2806.1,-3423.0,5.3,"Globe Oil Gas - Watson Bay",3,-4827.0,-3392.8,2.0,
"Going Spare",3,-632.9,1478.2,3.1,"Goliath Global",3,-4803.5,-308.0,3.1,"Goliath Global",3,-4757.8,2236.2,16.0,"Goliath Global",3,-4273.4,-861.2,6.8,"Goliath Global",3,-3760.6,-911.4,4.2,"Goliath Global",3,-3758.7,-993.6,4.0,
"Gran Calidad En Boat Detailing",3,-1312.3,-615.5,3.6,"Grand Majestic",3,-1077.1,-1303.7,3.9,"Grassrivers Center",3,-2682.0,-4732.4,3.1,"Grassrivers Center",3,-2531.3,-4598.6,2.7,"Gray Storage",3,-4712.4,1814.3,9.7,"Grayson Motel",3,-4238.5,7337.8,51.9,
"Griffin Range",3,-2320.4,1240.5,6.4,"Grime Fighters",3,-1376.3,-1090.6,3.7,"Guard Station",3,1164.9,2414.1,5.9,"Guardia Brothers",3,-2581.0,-3097.8,8.3,"Guardia Brothers Compound",3,-1133.0,395.1,8.0,"Gun Store",3,-6763.8,-103.7,8.2,
"Gun Store",3,-6746.1,4040.3,4.1,"Gun Store",3,-6422.9,2604.5,19.3,"Gun Store",3,-6420.9,-6345.5,3.0,"Gun Store",3,-5564.1,-1443.6,40.7,"Gun Store",3,-3298.3,4247.3,32.0,"Gun Store",3,-3205.1,-6681.6,3.5,
"Gun Store",3,-2573.4,-3047.6,11.3,"Gun Store",3,-2015.8,2811.2,23.5,"Gun Store",3,-1789.3,-2473.2,5.7,"Gun Store",3,-1712.3,420.1,4.8,"Gun Store",3,-1359.3,-598.4,4.2,"Gun Store",3,-1212.5,132.3,1.4,
"Gun Store",3,-1179.8,15.5,2.0,"Gun Store",3,-1177.2,-1198.4,3.8,"Gun Store",3,-265.5,1846.0,4.0,"Gun Store",3,-214.6,397.0,11.8,"Gun Store",3,1673.7,1379.2,3.7,"H J Edwards Airport",3,-5918.5,-2384.3,2.7,
"H J Edwards Airport",3,-5894.4,-2456.2,2.8,"H. R. Plastic Surgery",3,1499.9,2148.3,6.3,"H. S. Legal Services",3,-1491.3,904.2,3.8,"Hamlet Car Wash",3,-3002.6,-3243.7,10.1,"Hamlet Pawn Shop",3,-2549.7,-3622.1,9.3,"Hamlet Pharmacy",3,-2566.7,-3395.4,9.7,
"Hamlet Police Dept.",3,-2644.8,-3518.2,11.0,"Hamlet Storage",3,-2507.0,-3600.9,7.8,"Hamlet Thrift",3,-2604.8,-3593.1,9.4,"Hangar Services Vice",3,-1929.0,-348.5,3.4,"Hank's Waffles",3,-6185.9,4518.2,14.9,"Hargrove Service Co.",3,-6635.5,3013.7,4.1,
"Harper Apts",3,1691.9,976.5,4.7,"Harrelson Building",3,-896.4,326.6,3.1,"Harrison Harbor",3,1322.3,301.0,3.9,"Hathaway Apts",3,1944.2,137.0,3.4,"Haymarket",3,1262.0,594.4,3.8,"Hazelwood Nursery",3,-2249.2,-2543.6,4.2,
"Health Self Happiness",3,-1320.6,2896.2,11.4,"Heath",3,-818.1,-442.1,4.8,"Heathcliff Heights",3,303.5,1132.7,4.5,"Help Jason at the Old Hotel",3,-6808.9,3962.1,4.7,"Hickston Haul",3,-4273.3,-353.0,12.3,"High Tide Hotel",3,1928.2,1866.8,7.2,
"High Value Jewelry Store",3,-6848.7,227.7,15.4,"High Value Jewelry Store",3,-3174.5,-6666.0,4.9,"High Value Jewelry Store",3,-1205.6,-1712.8,9.7,"High Value Jewelry Store",3,-311.7,2307.1,7.0,"High Value Jewelry Store",3,-286.4,2220.2,12.1,"High Value Jewelry Store",3,1561.4,229.8,10.7,
"High Value Jewelry Store",3,1769.0,667.2,7.6,"Highway Patrol",3,-2529.1,7934.0,25.1,"Hill Climb Trial",3,-3752.2,4873.1,15.3,"Hillside Winery House",3,-3867.0,5318.9,56.5,"Hit Casa de Empeño",3,1773.6,1020.8,4.5,"Hog Stars",3,-2762.4,4070.2,23.6,
"Homeslice",3,1416.2,1258.2,3.2,"Homeslice",3,1732.3,1048.5,5.0,"Homeslice - Downtown",3,-215.4,445.6,11.2,"Hoopla Construction",3,1934.0,1709.3,5.4,"Hornback Farm",3,-5108.7,-1791.0,7.9,"Hortigro Hydroponics",3,-3080.4,2451.4,15.7,
"Hotel Sapphire",3,1673.0,1812.0,6.5,"IAA Black Site",3,-5708.4,-1637.0,5.3,"ICEGEM",3,-622.1,-182.7,4.8,"Illegal Campsite",3,-6331.9,4555.6,10.6,"Immaginazione",3,-373.0,2143.5,3.3,"In House",3,-231.6,2025.3,3.5,
"Infinity Tower",3,-378.9,2217.6,3.3,"Inkomplete Tattoo",3,-1183.6,1130.2,5.5,"International",3,-966.2,-1370.9,3.5,"Irons Building Supply",3,-3033.5,3945.2,22.2,"Island Dreams Boat Charters",3,-2028.1,-5704.3,5.6,"It's a Date!",3,-387.6,1741.8,2.8,
"Ivy Apartment Homes",3,-595.5,1092.2,6.2,"J. F. Seaplane Base",3,-1514.5,4477.4,22.0,"JDM International",3,-4590.3,3439.8,31.2,"Jack of Hearts",3,-676.6,1231.9,2.8,"Jackson Firearms",3,-1711.7,419.7,4.1,"Janjak's Garage",3,-1250.5,1201.7,5.1,
"Jason's House",3,-2351.6,-5522.8,8.4,"Jet Set Photography",3,-1669.2,246.4,3.5,"Jewelry Store",3,-6848.7,227.7,15.4,"Jewelry Store",3,-6432.3,3699.0,9.0,"Jewelry Store",3,-3174.5,-6666.0,4.9,"Jewelry Store",3,-2820.4,719.5,5.1,
"Jewelry Store",3,-2784.2,759.1,5.8,"Jewelry Store",3,-2781.3,4566.2,25.1,"Jewelry Store",3,-1205.6,-1712.8,9.7,"Jewelry Store",3,-918.1,-1041.1,12.8,"Jewelry Store",3,-694.7,-99.5,6.7,"Jewelry Store",3,-621.7,-164.4,10.1,
"Jewelry Store",3,-333.9,2265.1,14.2,"Jewelry Store",3,-300.0,171.1,12.4,"Jewelry Store",3,-299.8,94.0,13.0,"Jewelry Store",3,-286.4,2220.2,12.1,"Jewelry Store",3,1561.4,229.8,10.7,"Jewelry Store",3,1659.7,1354.1,7.8,
"Jewelry Store",3,1769.0,667.2,7.6,"Jia Luxury Condos",3,1719.2,2143.6,4.9,"Juice Loose",3,-1999.7,463.3,5.7,"Juliet Terrance Apts",3,-1436.5,-1201.2,5.3,"Juliet Terrance Apts",3,-1376.1,-1163.2,5.1,"June Import & Export",3,-6510.2,3555.0,5.3,
"Keep Safe Storage",3,-2109.6,346.2,3.6,"Kensinger Tower",3,-744.4,318.8,3.5,"Kenton",3,-2005.6,-5708.4,2.9,"Key Lento Canoes & Kayaks",3,-2312.9,-5732.0,4.2,"Key Lento Mini-Mart",3,-2798.0,-6294.3,5.0,"Keyline Painters",3,-2245.2,-5640.1,4.4,
"Killtelligence",3,-2785.9,7376.0,70.4,"King Gator Adventure Golf",3,-3880.6,705.8,5.1,"Kingfishers",3,-1435.6,-1346.0,15.0,"Kingfishers",3,-813.0,1420.5,7.1,"Kingfishers Compound",3,-4494.5,-4434.7,9.3,"Kingfishers Compound",3,-3488.9,-4487.2,8.4,
"Kingfishers Compound",3,-3026.1,-4132.0,3.5,"Kingfishers Dock",3,-3474.0,-4553.0,3.0,"Kingfishers Shack",3,-4509.9,-4430.2,4.3,"Kingfishers Shack",3,-3495.9,-4452.8,3.1,"Kingfishers Stilt House",3,79.0,-3049.0,2.4,"Kingfishers Trailer",3,-3494.4,-4513.6,4.0,
"Kingpin Bowling",3,-6414.8,3215.6,5.5,"Kirkwood Distribution",3,-650.4,1339.6,17.0,"Kolt & Associates",3,-6582.1,3905.5,8.5,"Kolt & Associates",3,-6361.5,3588.9,8.0,"Kolt & Associates",3,-4494.5,-4434.7,9.3,"Kolt & Associates",3,-2807.0,-3423.4,5.6,
"Kolt & Associates",3,-1689.4,-1953.3,13.6,"Kolt & Associates Compound",3,-6875.2,3924.8,15.0,"Kolt & Associates Compound",3,-6552.1,4274.9,20.0,"Kolt & Associates Compound",3,-6508.6,3564.7,14.3,"Kolt & Associates Compound",3,-6409.7,3217.5,26.5,"Kolt & Associates Compound",3,-6349.9,4315.0,15.0,
"Kowaachobee Hotel",3,-4059.4,740.8,3.6,"Krystal Inc Electronics",3,-1719.2,-1824.6,6.2,"L. S. Hair & Beauty",3,-4953.1,-3356.4,3.6,"LIC Office",3,-1589.7,-599.5,3.3,"LPL Building",3,-6491.6,3502.5,7.0,"LPL Building",3,-1177.3,-316.6,4.3,
"LPL Building",3,1068.6,2249.1,2.8,"LPL Substation",3,-6483.6,3477.2,6.1,"LPL Substation",3,-2694.7,971.3,3.8,"LPL Substation",3,-2249.0,-3439.4,7.5,"LPL Substation",3,-2050.6,-5611.6,4.4,"LPL Substation",3,-1238.3,7486.0,15.1,
"LPL Substation",3,-963.0,-656.4,3.0,"LPL Substation",3,-583.5,1556.3,3.2,"LTD Gas - Capri",3,-6864.8,544.1,2.0,"LTD Gas - Hamlet",3,-2584.0,-3035.1,10.1,"LTD Gas - Ocean Beach",3,1625.2,132.9,3.3,"LTD Gas Station",3,-6850.2,543.0,3.0,
"LTD Gas Station",3,-2584.2,-3047.6,11.0,"LTD Gas Station",3,1608.3,125.0,3.7,"La Perle Coin Laundry",3,-1159.1,1189.7,5.0,"La Villette",3,1909.7,1934.0,4.3,"Lado Del Rio Apts",3,-729.4,-1462.1,2.8,"Lagoon",3,1889.5,1054.2,4.8,
"Lake View Cabin",3,-2019.2,7045.9,41.8,"Lakeside Bank Shed",3,-1486.3,7308.1,35.8,"Land of Plenty Farms",3,-2432.9,6480.8,176.3,"Largemouth Bass",3,-4193.2,-3612.6,-7.5,"Las Palomas Restaurant",3,-1015.0,164.4,1.5,"Lazaretto Cruise Ship",3,340.5,-289.5,37.9,
"Ledford Motorcycles",3,-5518.4,6948.1,9.4,"Legendary Jewelry",3,1566.8,228.9,9.1,"Leonida Auto World",3,-2642.0,826.1,3.5,"Leonida Carrier Ltd",3,-2336.8,689.4,4.5,"Leonida Customs",3,-7664.0,4673.2,6.2,"Leonida Point",3,-450.8,-238.6,4.0,
"Leonida State Prison",3,-5345.6,1645.8,24.4,"Leonida State Prison",3,-5336.4,1536.0,24.5,"Leonida State Prison",3,-5263.4,1717.3,25.7,"Leonida State Prison",3,-5247.2,1445.9,24.4,"Leonida State Prison",3,-5212.0,1638.5,22.8,"Leonida State Prison",3,-5183.7,1766.3,27.0,
"Leonida State Prison",3,-5157.5,1865.6,29.0,"Leonida State Prison",3,-5146.0,1488.3,24.3,"Leonida State Prison",3,-5140.4,1632.0,26.1,"Leonida State Prison",3,-5058.4,1550.3,26.2,"Leonida State Prison",3,-5043.1,1676.8,27.0,"Leonida State Prison",3,-5022.2,1750.3,30.1,
"Leonida State Prison",3,-5002.2,1859.1,30.3,"Levelheaded Co.",3,-1751.6,387.4,3.5,"Limit Tower",3,-901.1,-133.7,113.8,"Liquor Store",3,-6362.9,3860.8,17.8,"Liquor Store",3,-3224.0,4260.0,28.7,"Liquor Store",3,-3094.8,-6520.0,4.7,
"Liquor Store",3,-2787.9,7371.3,70.3,"Liquor Store",3,-2479.2,-5968.0,4.5,"Liquor Store",3,-1984.3,-2157.7,5.1,"Liquor Store",3,-1071.3,1270.1,5.9,"Liquor Store",3,-757.5,1785.2,4.5,"Liquor Store",3,-654.4,1214.1,3.7,
"Liquor Store",3,-397.9,1257.0,3.0,"Liquor Store",3,1685.2,390.6,4.1,"Liquor Store",3,1732.1,1013.4,5.3,"Liquor Store",3,1776.4,1394.0,4.1,"Lisandra's Clothing",3,-2592.9,-3367.9,9.6,"Little Cuba Souvenirs",3,-1212.0,16.7,1.2,
"Locate High-End Car Shipment",3,1289.1,-580.6,5.2,"Lola's Cantina",3,-3198.4,4273.6,28.4,"Lombank",3,-1318.9,-1800.3,4.1,"Lombank",3,-1135.6,-1449.5,118.4,"Lombank",3,-585.5,-309.9,3.4,"Lombank",3,-347.1,1616.1,3.1,
"Lombank",3,1409.9,354.3,3.8,"Lombank",3,1654.7,32.3,3.3,"Lombank",3,1744.5,1316.8,4.0,"Los Bollos",3,-1217.7,-1809.8,4.1,"Los Bollos",3,-1161.5,-1193.8,4.8,"Lost Package",3,-3311.0,-4089.0,1.4,
"Lowballers Customs",3,-2234.2,298.2,3.9,"Lowrider Mod Shop",3,-2620.0,-7158.8,0.0,"Lucia's Vehicle",3,-487.2,1212.2,3.0,"Lucretia Law Group",3,-549.4,185.7,4.1,"Luxury Mod Shop",3,-2248.0,296.7,5.0,"Luxx Apollo Heights",3,1476.8,-25.1,8.0,
"Luxx Artemis Heights",3,1467.3,68.9,8.1,"M. Station Radar Base",3,-4931.6,-2544.3,3.0,"M7 Compound",3,-2495.5,-3354.1,9.0,"MID",3,-154.2,4027.5,6.8,"MID",3,1630.5,225.5,16.9,"MID",3,1781.0,1350.6,4.1,
"Maison Estaque",3,1640.6,2382.1,3.7,"Malibu Club",3,1300.0,1600.0,300.0,"Mamma Cita's Cafe",3,-937.3,-988.6,2.6,"Mamma Cita's Cafe",3,-723.5,-206.1,3.2,"Mamma Cita's Cafe",3,-531.1,-447.9,5.7,"Mamma Cita's Cafe",3,1683.6,1343.7,3.3,
"Manatee Basin",3,-1290.1,1308.4,5.3,"Manatee Motel",3,-3027.9,-4114.1,2.9,"Marbles",3,-4419.7,246.4,11.2,"Marbles",3,-3096.8,4308.0,25.0,"Marbles",3,-2006.8,-5333.8,8.0,"Marbles",3,-1283.8,-819.0,3.7,
"Marbles Counter",3,-281.8,93.8,3.0,"Marina Building",3,-4946.1,-3182.2,3.7,"Maritime Court",3,1304.9,1263.9,5.3,"Marlin Motors",3,-1646.2,-1745.4,5.5,"Maroon Key Air Force Station",3,-4473.0,-6927.6,3.9,"Marvin's Marine",3,-1352.6,-519.3,4.0,
"Maven",3,-512.5,530.4,175.7,"Maximo Grill",3,-2565.2,-3367.7,9.4,"McClane Ventilation",3,-2349.7,-3426.3,9.1,"McKittrick Farm",3,-4042.1,4068.9,38.4,"McKittrick Farm",3,-3963.5,4028.7,46.1,"Megamundo",3,-475.7,-312.9,4.1,
"Meridian Apts",3,-572.6,30.5,4.3,"Mezzasega Espresso",3,-6790.7,376.9,12.0,"Mezzasega Espresso",3,-899.6,-1088.1,7.7,"Mezzasega Espresso",3,-341.4,2085.9,4.1,"Mezzasega Espresso",3,-204.9,3975.6,6.8,"Mezzasega Espresso",3,1591.0,1313.9,3.1,
"Mile Zero Air Station",3,-7357.4,-6384.1,3.6,"Mile Zero Air Station",3,-7212.5,-7011.0,4.1,"Mile Zero Air Station",3,-7177.9,-6867.5,4.1,"Mile Zero Air Station",3,-7143.0,-7174.4,4.7,"Mile Zero Air Station",3,-6976.9,-6599.2,3.9,"Milk King",3,-1265.3,-1653.9,9.6,
"Milk King",3,-206.4,-89.1,9.1,"Milk King",3,-180.7,4007.2,6.8,"Milk King",3,1630.6,302.9,3.2,"Milk King",3,1822.3,1348.6,4.2,"Milk King",3,1921.9,-172.0,2.7,"Montana Verde Apts",3,-1122.8,-184.6,3.8,
"Moonstone Boutique",3,-2947.5,-6376.9,3.3,"Mount Hailes Club",3,-1147.3,5338.4,35.5,"Mount Hailes Club",3,-988.2,5448.3,42.5,"Muscle Mod Shop",3,-755.8,654.9,3.9,"NINE1NINE",3,-2638.3,855.4,3.7,"NINE1NINE",3,-669.5,472.7,4.9,
"National Coast Guard",3,-7556.7,1984.6,2.9,"National Coast Guard",3,1088.7,-49.8,12.0,"Nauticus Condos",3,-483.6,429.2,4.4,"Neo Paloma Apts",3,-853.8,-802.9,4.5,"New Avalon Apts",3,-649.8,1118.3,3.7,"New Quay Plaza",3,-459.7,-147.0,7.4,
"New Shores Apts",3,1758.6,277.3,4.1,"New Wave Customs",3,-2100.1,-5686.7,5.2,"Nifty Threads",3,-2674.8,-6116.5,4.9,"Nola",3,-6892.0,273.0,14.4,"Nola",3,-1306.3,-1633.5,8.6,"Nola",3,-245.1,2178.6,3.6,
"Nola",3,1666.9,1321.6,3.2,"Nola",3,1753.3,-144.1,4.1,"Nova Auto Repair",3,-2485.6,-3375.0,10.0,"Ocala Court",3,1891.2,-121.8,2.9,"Ocean Bay Apts",3,2037.6,963.6,4.3,"Off-Road Mod Shop",3,-3020.6,3958.0,25.4,
"Olde Stogies",3,1511.0,2052.9,5.7,"Olsen Paper Co.",3,-6465.0,3107.3,5.1,"One Eyed Willie's",3,-1850.2,5649.4,28.7,"One Stop Liquor",3,-3093.7,-6522.7,4.5,"One Stop Liquor",3,1775.6,1396.2,4.1,"One for the Road",3,-6374.9,3523.0,5.8,
"Orlov Logistics",3,-1918.9,398.2,3.5,"Otaria",3,352.5,1682.1,3.0,"Out for Delivery",3,-2546.6,-3019.0,11.3,"Oval Trial",3,-3883.5,5007.0,17.8,"Overkeel Boatyard",3,-1166.2,7614.0,4.0,"Oyster Point Gas Stop",3,-6547.9,3122.1,2.2,
"Ozius",3,-493.4,1503.3,3.2,"P. B. Luxury Condos",3,-1363.1,-2100.0,9.1,"P. B. Luxury Condos",3,-1353.3,-2159.2,9.2,"PTT Compound",3,-1689.4,-1953.3,13.6,"PTT Youngin$",3,-2460.4,-5981.4,4.4,"Palmer Fisheries",3,-5401.9,-3121.7,4.2,
"Palmis Liquor",3,-1071.1,1271.6,5.1,"Paper Boys",3,-1017.1,2918.0,11.0,"Paradise RV Park",3,-4043.7,-3123.8,7.5,"Paradise Taxi",3,-2375.6,493.2,3.5,"Paradise Wines",3,-3732.8,5583.1,76.1,"Paradise Wines",3,-3465.1,5357.2,48.3,
"Park Apts",3,-1666.3,-568.9,6.7,"Parlor Apts",3,-1338.1,730.8,4.9,"Paul Fisher & Sons",3,-5157.0,-3166.4,5.0,"Pawn & Gun",3,-6341.6,3364.7,5.8,"Pawn & Gun",3,-755.3,655.5,3.9,"Pawn City",3,-1452.0,-599.2,3.4,
"Pawn Shop",3,-6547.9,3122.2,4.9,"Pawn Shop",3,-6436.5,3059.5,11.5,"Pawn Shop",3,-6375.0,3844.6,20.5,"Pawn Shop",3,-4874.1,-3420.8,11.5,"Pawn Shop",3,-2541.4,-3623.8,11.7,"Pawn Shop",3,-1764.1,-2217.3,8.5,
"Pawn Shop",3,-1660.3,-2077.7,7.9,"Pawn Shop",3,-1450.0,-584.6,6.0,"Pawn Shop",3,-1186.4,696.8,9.0,"Pawn Shop",3,-1180.5,228.1,4.1,"Pawn Shop",3,-1170.4,1109.5,7.7,"Pawn Shop",3,-791.2,899.3,5.3,
"Pawn Shop",3,-671.8,1176.2,5.4,"Pawn Shop",3,-660.1,216.7,3.7,"Pawn Shop",3,-645.3,1175.2,3.4,"Pawn Shop",3,-624.7,1661.7,8.4,"Pawn Shop",3,1778.6,1018.8,7.1,"Pay 'n' Spray",3,-6529.5,-199.0,9.9,
"Pay 'n' Spray",3,-6331.1,2774.9,13.2,"Pay 'n' Spray",3,-6229.5,-761.2,8.5,"Pay 'n' Spray",3,-5319.5,1114.4,58.3,"Pay 'n' Spray",3,-4085.0,-2374.8,27.7,"Pay 'n' Spray",3,-2676.3,3248.9,12.8,"Pay 'n' Spray",3,-2484.5,-6042.4,5.9,
"Pay 'n' Spray",3,-1336.2,-421.8,7.7,"Pay 'n' Spray",3,-1306.0,995.9,5.6,"Pay 'n' Spray",3,-93.3,1925.9,4.2,"Pay 'n' Spray",3,162.5,4024.5,6.5,"Pay 'n' Spray",3,1647.0,1745.5,4.8,"Payday Loans Store",3,-2234.6,-3260.9,10.5,
"Payday Loans Store",3,-1653.4,-2046.5,5.2,"Payday Loans Store",3,-1298.3,442.5,14.5,"Payday Loans Store",3,-1150.8,1010.1,7.0,"Peacock Bay Condos",3,-1155.9,-2003.3,7.0,"Pearl Hair Salon",3,-6324.4,3283.0,5.4,"Peewees",3,-1662.6,-2362.4,5.1,
"Peewees",3,-1388.6,2871.4,11.1,"Peewees",3,-1340.2,540.5,3.0,"Peewees Counter",3,-160.9,-66.8,4.4,"Pegassi Residences",3,-11.6,-913.9,185.4,"Pegassi Residences",3,46.5,-1057.8,13.7,"Pelican Valley Center",3,-3815.3,-2650.4,14.0,
"Penny Haus",3,-752.6,-1268.5,3.1,"Perkins Deli",3,-386.1,1537.8,4.4,"Pet Pep Veterinary",3,-6873.4,-9.0,10.0,"Phil's Ammu-Nation",3,-1789.6,-2474.0,5.1,"Piker Financial Center",3,-484.5,-450.6,4.4,"Pizza Pete",3,-596.4,654.2,3.3,
"Plate Mount",3,-4166.9,4723.4,27.5,"Plaza Island Motel",3,-5151.7,-3125.2,3.9,"Podium Sports",3,-1738.9,-2419.4,12.0,"Podium Sports",3,-912.5,-997.5,2.6,"Podium Sports",3,-318.0,117.4,8.3,"Podium Sports",3,-279.7,3962.7,6.8,
"Podium Sports",3,1454.6,1293.9,3.3,"Podium Sports",3,1619.7,212.9,11.1,"Pollo Diablo",3,-2354.2,-3257.0,10.7,"Pollo Diablo",3,-1619.8,-482.8,3.3,"Pollo Diablo",3,-1388.4,6437.4,43.0,"Pollo Diablo",3,-616.7,4848.8,24.5,
"Pollo Diablo",3,1640.6,286.5,3.2,"Pollo Diablo Counter",3,-216.6,-40.4,4.4,"Poppers Convenience",3,-4925.5,-3425.4,3.1,"Port VC Offices",3,335.5,-441.9,6.4,"Port VC Terminal",3,236.5,-348.0,5.0,"Port VC Terminal",3,337.5,-402.3,5.1,
"Powell's Construction",3,-6249.0,3475.3,8.6,"Prairie Court",3,-6500.7,3792.1,17.0,"Presidential Bunker",3,132.4,5294.0,3.5,"Prestige Firearms",3,1672.7,1381.3,5.3,"Prince Minimarket",3,-1001.4,1358.9,5.3,"Private Residence",3,-773.9,1138.6,3.1,
"Pronto Art",3,-316.7,1667.3,3.0,"Psychic Fortune Teller",3,-2956.1,-6512.0,4.6,"Quick Buck",3,-629.1,1644.7,5.8,"Quick Buck Loans",3,-2552.0,-3641.9,9.3,"Qwick-Fix Autocare",3,-6745.8,2511.6,14.7,"R. Willis Jr. Supplies",3,-3157.9,6956.8,139.9,
"RON Gas - Balsero",3,-2759.0,916.8,5.2,"RON Gas - Balsero",3,-2058.7,1134.2,6.7,"RON Gas - Bayside",3,-68.9,1928.4,4.1,"RON Gas - Little Cuba",3,-1057.0,203.8,4.5,"RON Gas - Salton",3,-1979.5,176.8,3.4,"RON Gas - Southside",3,-1695.7,-1755.1,6.5,
"RON Gas - Washington Beach",3,1647.1,1745.2,5.0,"RON Gas Station",3,-2750.0,918.0,4.0,"RON Gas Station",3,-2067.7,1145.2,7.0,"RON Gas Station",3,-1979.5,176.9,3.7,"RON Gas Station",3,-1709.2,-1772.6,6.0,"RON Gas Station",3,-1053.4,212.0,3.0,
"RON Gas Station",3,-74.6,1937.4,4.0,"RON Gas Station",3,1643.8,1732.6,4.0,"Raceway Garage",3,-6786.2,2331.2,18.8,"Racing Challenge",3,-6508.6,3564.7,14.3,"Racing Challenge",3,-2029.1,3909.9,27.5,"Racing Mod Shop",3,-2248.0,296.7,5.0,
"Radio Station",3,-7499.5,3260.3,37.0,"Radio Tower Office",3,-2514.4,-2352.7,3.4,"Radio Tower Office",3,-2054.7,3311.2,20.0,"Ramon's Groceries",3,-2583.8,-3293.7,9.8,"Randy's Big Gas Mart",3,-4849.5,-3373.8,4.1,"Ranger Station",3,-8004.2,-529.4,3.7,
"Ranger Station",3,-4746.7,5979.1,229.6,"Raul's Houseboat",3,-785.5,-1984.7,1.3,"Raul's Houseboat",3,592.0,3698.0,3.2,"Raul's Houseboat",3,1304.5,-59.5,2.4,"Recovery Center",3,-7542.4,2010.9,2.9,"Redshaw's Gasoline",3,-3155.3,6972.4,139.8,
"Redshaw's Store",3,-3153.3,6972.5,139.9,"Reggie's Soul Food",3,-1978.5,-2002.0,5.2,"Research Facility",3,-3956.6,-4101.0,3.5,"Rewind Video",3,-1410.5,841.2,5.7,"Richardson Hunting",3,-5563.4,-1441.7,41.6,"Richardson Jewelry",3,-680.4,-100.3,4.8,
"Rickie's Tires Co.",3,-2722.1,4376.5,24.0,"Rico Huxley Hotels",3,-569.3,-608.8,3.1,"Ride & Glide",3,-1807.6,108.2,3.5,"Rideout Customs",3,-863.6,964.4,4.3,"Righto Cash & Carry",3,-2758.4,-3347.8,11.7,"Robusta Coffee",3,1787.6,476.5,3.7,
"Rodgers Ranch",3,-5960.0,4544.0,10.6,"Roof Lights",3,-4169.8,4722.9,26.1,"Royal Bay Marina",3,-4582.9,-3290.2,2.7,"Rushwood Logging",3,-1423.9,6809.3,34.3,"Rushwood Logging",3,-1422.6,7043.5,32.3,"Rushwood Logging",3,-961.4,6549.3,7.4,
"Ruth & Tamar's Market",3,-845.5,1730.8,6.9,"S. P. Construction",3,-1277.8,-575.4,3.6,"Saber Shipping",3,-1561.6,592.3,4.4,"Safe Hands Storage",3,-4392.6,-253.0,13.1,"Sahara",3,-804.3,-1138.5,4.0,"Sahara Arena",3,-367.5,467.0,7.3,
"Sahara Network Data",3,-4292.4,-1837.8,21.0,"Samuel's Carpentry",3,-960.0,1126.5,4.6,"San4San",3,-3026.1,-4132.0,3.5,"San4San Compound",3,-1277.9,1208.4,6.5,"San4San Stash House",3,-785.3,1703.5,5.8,"Sands Of Time",3,295.8,4474.8,8.5,
"Sarena's Bargain Store",3,-6538.6,3602.3,5.1,"Schlott Construction",3,-2031.2,-2040.1,5.3,"Sequoia Theater",3,-2597.3,-3459.9,9.3,"Seville Tower",3,1874.7,1679.1,8.6,"Shady Grove Mall",3,-791.7,-253.3,3.0,"Shellard Farm",3,-5115.4,480.5,15.2,
"Shiloh Apts",3,1780.2,214.9,5.4,"Ship Shapes",3,-1035.5,1601.3,5.1,"Shoe Store",3,-6938.0,326.8,12.5,"Shoe Store",3,-6875.2,3924.8,15.0,"Shoe Store",3,-6362.9,3890.2,17.9,"Shoe Store",3,-2425.3,-5887.2,3.4,
"Shoe Store",3,-1736.4,-2416.2,10.6,"Shoe Store",3,-1184.1,57.6,1.4,"Shoe Store",3,-912.6,-997.7,2.9,"Shoe Store",3,-563.8,-68.9,3.3,"Shoe Store",3,-318.4,117.3,8.7,"Shoe Store",3,-211.3,2240.4,3.2,
"Shoe Store",3,1438.1,1290.5,3.4,"Shoe Store",3,1572.8,1226.2,3.6,"Shoe Store",3,1619.4,212.6,9.7,"Shoe Store",3,1764.6,633.7,4.4,"Shore Club",3,-386.1,1044.6,3.3,"ShoreFront",3,-5055.2,-3273.2,5.0,
"ShoreFront",3,-2763.1,4374.9,23.3,"ShoreFront",3,-1354.0,802.6,4.7,"ShoreFront",3,-761.9,-228.8,3.2,"ShoreFront",3,1621.8,231.2,10.8,"ShoreFront",3,1766.1,1145.4,4.1,"ShoreFront HQ",3,-425.0,-496.8,192.9,
"Shoreman Ships Co.",3,-6394.2,-6263.7,2.8,"Shrimp and Save",3,-2811.7,-6320.5,4.6,"Sinfrontera Bank",3,-940.0,-1250.2,8.0,"Sixth & Harper",3,1564.5,216.9,3.1,"Ski Surgeon",3,782.4,-1800.0,3.2,"Sky Garage",3,-18.3,-900.1,164.9,
"Sky Veranda Motel",3,-4951.9,-3525.6,4.4,"Slator Towing Inc",3,-1440.0,-1336.9,4.8,"Slice City",3,1792.1,737.0,4.3,"Slinger",3,-1761.9,-2422.8,11.4,"Slinger",3,-1294.7,-1640.4,4.4,"Slinger",3,-891.3,-1032.8,7.8,
"Slinger",3,-766.0,-283.2,4.7,"Slinger",3,-344.6,2097.7,4.8,"Slinger",3,1673.2,1342.7,3.3,"Sloppy Molly's",3,-5272.5,-2969.1,3.6,"Snoozing Manatee",3,1814.2,108.8,7.1,"Snorkel Head",3,-4111.4,4702.1,33.5,
"Sound4Sound",3,-408.8,1914.9,3.6,"South Shore Tower",3,-654.0,-1290.4,2.8,"Souvenir Clothes Store",3,1732.7,434.1,3.9,"Spin-itch!",3,-1067.2,-1239.9,3.2,"Spin-itch!",3,-299.3,115.8,9.2,"Spire Theatre",3,-1212.8,73.4,1.1,
"Sports Bike Mod Shop",3,-366.5,1509.7,3.4,"Sports Clothes Store",3,-818.0,-566.0,3.2,"Sports Clothes Store",3,-665.6,-281.6,3.1,"Sports Clothes Store",3,-167.5,-99.6,3.6,"Sports Clothes Store",3,1588.3,241.1,15.5,"Sports Clothes Store",3,1725.4,1182.0,5.2,
"Sports Clothes Store",3,1815.8,1314.0,4.3,"Sports Clothes Store",3,1875.5,853.5,4.7,"St. Vitus ICU",3,942.6,2180.8,2.8,"St. Vitus Medical",3,986.1,2153.1,3.9,"St. Vitus Medical",3,1026.8,2078.6,3.2,"St. Vitus Treatment",3,1194.0,2139.0,2.9,
"Starlet Motel",3,-5366.1,3489.6,67.0,"Starlet Motel",3,-5325.6,3443.1,67.0,"Stash House",3,-6364.7,4329.2,12.9,"Status Auto Imports",3,-587.6,1457.0,5.0,"Steamy Studios",3,-1247.9,0.8,1.6,"Steering Wheel",3,-4178.5,4766.5,25.2,
"Steven Construction",3,-2505.2,-6001.8,5.0,"Stockyard Speedshop",3,-249.9,1947.0,3.9,"Stockyard Speedshop Rentals",3,-423.8,1779.5,3.4,"Stone Hills Sawmill",3,-4049.7,6901.4,98.9,"Stone Hills Sawmill",3,-3971.2,6858.9,101.8,"Street Racing",3,-6622.4,-127.7,8.7,
"Sumerian",3,-262.4,833.1,4.7,"Sunlite Motel",3,1914.7,415.5,7.7,"Sunrise Autos",3,-1638.5,-1787.7,5.6,"Sunrise Motel",3,-947.4,-930.3,3.2,"Superior Auto Parts",3,-1132.7,730.6,4.7,"Swamp Run Trial",3,-3724.5,4967.2,15.4,
"Swamped",3,-2453.7,-5833.7,4.0,"Swampy Sal's Safari",3,-3303.3,1402.7,4.7,"Sweet Taylor Farms",3,-3598.6,3632.0,31.7,"Sweetbay Inn",3,-6823.7,158.7,15.9,"Switchback Point",3,-2674.2,6286.9,195.6,"Synthetics Lab",3,-2679.7,540.3,3.7,
"Synthetics Lab",3,-1980.5,838.8,3.7,"Synthetics Lab",3,-1849.3,518.6,3.5,"Synthetics Lab",3,-1684.6,-30.3,3.8,"Synthetics Lab",3,-1518.9,-704.9,4.2,"Synthetics Lab",3,-1454.3,-1306.4,7.0,"Synthetics Lab",3,-1432.0,803.1,7.4,
"Synthetics Lab",3,-1248.2,991.1,6.3,"Synthetics Lab",3,-1178.5,1343.9,5.5,"Synthetics Lab",3,-1104.6,-971.0,6.0,"Synthetics Lab",3,-1087.5,796.2,5.5,"Synthetics Lab",3,-1060.7,1138.7,6.0,"Synthetics Lab",3,-1034.3,95.5,2.7,
"Synthetics Lab",3,-909.7,912.7,5.1,"Synthetics Lab",3,-763.8,1246.8,6.7,"Synthetics Lab",3,-733.8,946.3,3.4,"Synthetics Lab",3,-688.9,1558.0,4.3,"Synthetics Lab",3,-648.7,1112.6,6.6,"Synthetics Lab",3,-606.1,1053.7,3.8,
"Synthetics Lab",3,-421.5,2110.5,3.5,"Taco Bomb",3,-5248.2,3515.2,65.4,"Taco Bomb",3,-4245.8,7170.8,65.9,"Taco Bomb",3,-1305.3,2537.9,11.9,"Taco Bomb",3,-17.8,4201.5,5.0,"Taco Jonudo",3,1732.0,1054.2,4.9,
"Tactical Outlet Guns",3,-2015.2,2811.0,23.4,"Tangelo Fruit Packing",3,-3149.6,2675.3,10.1,"Tasty Temaki",3,-911.3,-1073.9,2.7,"Tasty Temaki",3,-205.1,3998.7,6.8,"Tasty Temaki",3,1638.1,301.1,3.2,"Tattoo Parlor",3,-9080.4,4378.4,-120.0,
"Tattoo Parlor",3,-6396.4,3627.5,8.9,"Tattoo Parlor",3,-2743.9,4363.4,23.8,"Tattoo Parlor",3,-2555.5,-3448.0,9.7,"Tattoo Parlor",3,-2116.0,-5481.1,5.4,"Tattoo Parlor",3,-1368.8,403.6,2.6,"Tattoo Parlor",3,-1184.7,1127.9,5.6,
"Tattoo Parlor",3,-1055.0,1394.0,4.7,"Tattoo Parlor",3,-679.5,470.7,8.0,"Tattoo Parlor",3,1797.5,969.2,4.2,"Tech Point",3,-686.4,-837.2,5.1,"Tech Point",3,1450.4,1316.1,3.1,"Temner Technologies",3,-6621.2,486.2,13.0,
"Tequesta Guns",3,-1175.9,-1200.2,3.2,"Tequesta Tides",3,-520.0,-798.6,4.3,"The Borough Condos",3,-861.0,-1535.8,8.6,"The Fitz-Gerald",3,1889.6,1406.0,6.0,"The Grain of Truth",3,1344.9,505.6,4.4,"The High Life Hotel",3,1963.6,-270.4,8.1,
"The Impaler",3,-2899.5,4321.2,23.0,"The Inked Mermaid",3,-2115.6,-5481.2,5.2,"The Jack of Hearts",3,-2246.5,-5273.8,4.2,"The Kimberley Hotel",3,1925.6,968.9,6.1,"The Rusty Anchor",3,-2246.2,-5274.1,4.1,"The Rusty Anchor",3,-466.6,1231.9,3.8,
"The Vault",3,-671.1,472.6,4.5,"This / That",3,-240.4,3952.4,6.8,"This / That",3,-234.0,2324.7,3.3,"This / That",3,1703.0,-145.0,3.7,"This / That",3,1734.3,579.7,3.4,"Three Needles",3,-4761.0,5469.4,100.0,
"Thrift Clothes Store",3,-6355.8,2777.3,13.1,"Thrift Clothes Store",3,-2605.2,-3592.1,9.5,"Thrift Clothes Store",3,-1017.6,1428.8,5.0,"Thrift Clothes Store",3,-382.9,1809.5,3.6,"Thrift Clothes Store",3,-366.3,1723.0,3.0,"Thrillbillies",3,-4820.3,4348.9,22.3,
"Tisha-Wocka Market",3,-2786.8,737.8,13.8,"Torreri Bread",3,-896.7,100.4,3.1,"Torreri Bread",3,-337.2,231.2,3.3,"Torreri Bread",3,1414.6,1272.2,3.2,"Transport Security",3,-1861.1,-1011.8,4.6,"Trawls Deep",3,-3251.1,-6562.2,3.1,
"Trotman's",3,-1124.6,6470.7,31.7,"Truck Bed Lights",3,-4173.7,4768.1,25.8,"Tucker's Citrus Farms",3,-3756.3,2947.2,30.2,"Tuner Mod Shop",3,-6860.2,543.3,4.0,"Tureaud Block Company",3,-5525.5,-589.2,3.8,"Two Wheel Fury Motorsports",3,-2074.0,-2097.8,5.0,
"U.S. National Mail",3,-2083.4,425.2,3.5,"US-9 - A",3,-6614.0,3559.6,5.4,"Uncle Jack's Liquor",3,-6362.7,3860.7,17.9,"Uncle Jack's Liquor",3,-821.0,-971.5,2.6,"Uncle Jack's Liquor",3,-398.9,1254.8,3.8,"Under the Bridge",3,-5231.5,3528.5,65.2,
"Underwater Research Facility",3,-8784.3,-6747.8,-33.6,"Urban Edge",3,1510.4,1345.6,3.6,"V. C. Boat Storage",3,-1359.4,-193.9,4.6,"V. C. Metro Station",3,-2163.0,-772.0,16.3,"V. C. Metro Station",3,-1484.9,-167.1,3.5,"VC Heights Apts",3,-465.4,1229.1,3.6,
"VCIA",3,-2218.3,-772.0,21.0,"VCIA",3,-1927.5,-502.6,3.2,"VCIA",3,-1712.9,-1405.3,2.7,"VCIA",3,-1628.1,-1280.5,2.7,"VCIA Allied Air Hangar",3,-2056.1,-482.4,5.8,"VCIA Central Terminal",3,-2337.4,-763.5,10.1,
"VCIA Concourse E",3,-2619.7,-770.9,113.2,"VCIA Gator Parking",3,-2181.1,-889.4,4.5,"VCIA Gator Parking",3,-2181.0,-791.0,4.5,"VCIA Gator Parking",3,-2110.2,-790.9,4.4,"VCIA Gator Parking",3,-2110.1,-889.4,4.6,"VCIA Manatee Parking",3,-2170.6,-699.7,4.3,
"VCIA Manatee Parking",3,-2100.4,-699.6,4.5,"VCIA N. Terminal",3,-2260.0,-654.2,10.1,"VCIA N. Terminal",3,-1999.3,-562.4,5.0,"VCIA N. Terminal D3",3,-2380.8,-509.3,5.0,"VCIA N. Terminal D6",3,-2493.5,-508.4,5.0,"VCIA S. Terminal",3,-2280.1,-871.8,10.1,
"VCIA Walkway",3,-2254.1,-831.7,24.1,"VIVI'S Vegan Deli",3,-6882.4,183.4,14.2,"Valdemar",3,-1116.7,-284.5,4.2,"Valentín's Cuisine",3,-2543.7,-3450.2,9.6,"Vargo's Gas",3,-881.8,884.3,4.1,"Velvet Palm Motel",3,-1139.6,-971.8,2.4,
"Venture Apts",3,-1310.7,634.9,4.3,"Venus Fitness",3,1599.9,365.8,4.3,"Versal Marine",3,743.9,-1771.0,3.0,"Vetiver Minimarket",3,-1014.9,1537.2,4.7,"Vice Auto Customs",3,-1621.2,412.1,3.5,"Vice City Casino",3,-107.5,3136.7,3.0,
"Vice City Hall",3,-971.5,-2165.6,3.7,"Vice City Hospital",3,-1100.2,947.0,6.6,"Vice City Oceanarium",3,-14.1,-1746.6,8.6,"Vice City Oceanarium",3,131.8,-1599.1,4.7,"Vice City Police Department",3,-1276.3,-1414.8,4.0,"Vice Civic Center",3,-915.0,90.0,2.9,
"Vice Decor District Stall",3,-296.4,2161.7,2.8,"Vice Noveltease",3,-201.7,2040.8,3.2,"Vice Print",3,-2014.2,356.6,3.5,"Vice Re:Designed",3,1481.9,2164.3,5.6,"Vice Seven Condos",3,-1059.7,-1049.3,2.7,"Vice-Dale Police Dept.",3,-793.5,804.2,5.6,
"Vice-Dale Sewage",3,-3265.8,-1259.0,9.7,"Vice-Dale Sewage",3,-1862.8,3702.4,23.6,"Vice-Dale Sewage",3,-1408.1,-2822.9,4.8,"Vice-Dale Water Dept.",3,-1258.9,-409.2,4.5,"Victor's Autocare",3,-1051.1,1201.3,5.3,"Vintage Mod Shop",3,-2138.3,-5535.2,5.3,
"Vinyl Mod Shop",3,-755.8,654.9,3.9,"Vista Al Mar Apts",3,-1042.7,262.2,3.3,"Volcano Coffee Co.",3,-6959.6,469.9,8.2,"Volcano Coffee Co.",3,-500.9,-207.3,3.8,"W. Thacker Manor",3,-1265.8,836.4,10.4,"WM Boat Repairs",3,-5217.1,-2912.9,2.8,
"Walker Farm",3,-4739.3,4143.5,43.8,"Wash Haus",3,1690.1,2273.6,9.2,"Wash House",3,-2052.3,3802.3,25.8,"Washed Ashore",3,-213.6,-68.6,4.2,"Waste Services",3,-2416.3,2689.4,25.0,"Waste Services",3,-2374.6,2514.8,11.1,
"Waste Water Plant",3,444.3,-1391.4,5.1,"Waste Water Plant",3,472.0,-1238.7,4.5,"Waste Water Plant",3,533.0,-1406.3,5.7,"Waste Water Plant",3,571.5,-1194.4,5.2,"Waste Water Plant",3,728.0,-1363.1,5.1,"Wasteland Off-Road",3,-6306.0,4216.0,23.7,
"Water Control Plant",3,-1633.5,1396.4,3.7,"Waterfront Suites",3,1137.9,2365.6,5.6,"Waterway Coastal",3,-1190.1,-717.7,3.5,"Watkins Auto Parts",3,-6450.8,3273.4,4.5,"Watson Bay",3,-4184.7,-3271.1,5.4,"Watson Bay Safehouse",3,-4582.7,-2945.8,2.4,
"Waxman Island",3,659.0,14.1,2.4,"We Have Shoes",3,-6362.7,3890.2,17.8,"We Have Shoes",3,-1184.3,57.5,1.4,"We Have Shoes",3,-563.8,-63.8,4.3,"We Have Shoes",3,-318.2,243.9,8.3,"We Have Shoes",3,1572.8,1224.9,3.7,
"Wells Rosa",3,-1271.3,-1766.4,4.1,"Whisler Motorsport",3,-6417.0,2585.7,17.9,"White Sand Pawn",3,-1160.8,1109.4,5.5,"Wild Hog Airfield",3,-7241.5,3421.1,7.5,"Wildland Zoo",3,379.3,425.0,4.7,"Willie's Service Center",3,-1425.1,-550.4,3.4,
"Wonder Whale",3,-2936.9,-6408.3,4.4,"Woodhatch",3,-6764.3,-105.2,7.6,"Woodland Whisper",3,-1911.6,7065.5,48.4,"Worn Out Warehouse",3,-1622.4,441.4,4.5,"Wyman's Auto Salvage",3,-5982.3,-177.1,3.6,"Xero Draper Refinery",3,-7501.5,5389.5,6.3,
"Xero Gas + 247",3,936.4,2907.6,6.0,"Xero Gas - Ambrosia",3,-2659.5,4158.6,24.3,"Xero Gas - Belville",3,-1421.1,2522.9,13.7,"Xero Gas - Buckskin Swamp",3,-3634.5,750.9,2.9,"Xero Gas - Buckskin Swamp",3,-3560.0,834.5,7.1,"Xero Gas - Capri",3,-6529.6,-200.6,11.2,
"Xero Gas - Crosstown",3,-713.9,1145.2,2.1,"Xero Gas - Grassrivers",3,-6229.5,-761.2,8.5,"Xero Gas - Grassrivers",3,-4099.9,-2380.0,25.6,"Xero Gas - Hamlet",3,-3255.6,-2954.5,7.7,"Xero Gas - La Perle",3,-647.3,1913.6,3.9,"Xero Gas - Millport",3,-1275.9,6350.8,68.9,
"Xero Gas - Rockridge",3,-1302.8,985.6,3.3,"Xero Gas - Salton",3,-1567.8,-75.6,3.3,"Xero Gas - South Kelly County",3,-5319.5,1114.4,58.3,"Xero Gas - South Kelly County",3,-4488.6,224.2,12.6,"Xero Gas - Southside",3,-1672.0,-2190.2,5.2,"Xero Gas - Southwind",3,-6393.8,-6403.9,3.2,
"Xero Gas - Tequesta",3,-1081.7,-897.5,2.8,"Xero Gas - Waning Sands",3,159.2,4040.7,3.6,"Xero Gas - Washington Beach",3,939.3,2909.1,7.4,"Xero Gas Station",3,-8378.7,2287.3,2.7,"Xero Gas Station",3,-6533.4,-188.4,9.8,"Xero Gas Station",3,-6383.6,-6400.4,4.6,
"Xero Gas Station",3,-6227.8,-776.7,7.8,"Xero Gas Station",3,-5308.8,1098.1,57.7,"Xero Gas Station",3,-4096.8,-2372.6,25.0,"Xero Gas Station",3,-3627.4,740.5,4.3,"Xero Gas Station",3,-3559.9,830.9,21.9,"Xero Gas Station",3,-2661.8,4155.5,23.7,
"Xero Gas Station",3,-1670.8,-2185.2,5.0,"Xero Gas Station",3,-1572.0,-87.0,4.0,"Xero Gas Station",3,-1423.8,2517.1,14.9,"Xero Gas Station",3,-1296.0,1004.2,4.0,"Xero Gas Station",3,-1275.9,6350.8,40.4,"Xero Gas Station",3,-1108.0,-886.6,5.4,
"Xero Gas Station",3,-708.5,1150.1,3.2,"Xero Gas Station",3,-625.8,1913.6,3.3,"Xero Gas Station",3,160.5,4033.9,4.7,"Y Hotel",3,1960.4,1571.3,4.5,"Yard Wrestling Ring",3,-2827.8,-3349.4,5.5,"Zak's Liquor",3,-760.0,1785.4,3.5,
"Zekes Gadgets",3,-2592.2,-3170.3,10.2,"Ziggy's Auto Shop",3,-1028.2,1283.2,4.8,"¡Bienvenidos!",3,-1058.9,160.8,3.2,"¡Superprecios! Market",3,1791.5,45.7,3.6,"Übermacht Dealers",3,-1625.1,-1876.8,5.3,
}

local CELL = 64.0
local grid: { [number]: { number } }? = nil

local function cell_key(cx: number, cy: number): number
    return (cx + 10000) * 20000 + (cy + 10000)
end

local function ensure_grid(): { [number]: { number } }
    if grid ~= nil then
        return grid
    end
    local g: { [number]: { number } } = {}
    for i = 1, #PLACES, 5 do
        local cx = math.floor((PLACES[i + 2] :: number) / CELL)
        local cy = math.floor((PLACES[i + 3] :: number) / CELL)
        local k = cell_key(cx, cy)
        local bucket = g[k]
        if bucket == nil then
            bucket = {}
            g[k] = bucket
        end
        table.insert(bucket, i)
    end
    grid = g
    return g
end

function Data.lookup_vehicle(model_hash: string): (string?, string?)
    if model_hash == "" then
        return nil, nil
    end
    local k = string.upper(model_hash)
    if string.sub(k, 1, 2) == "0X" then
        k = string.sub(k, 3)
    end
    local hit = VEHICLES[k]
    if hit ~= nil then
        return hit[1], hit[2]
    end
    return nil, nil
end

function Data.lookup_place(x: number, y: number, z: number): string?
    local g = ensure_grid()
    local cx0 = math.floor(x / CELL)
    local cy0 = math.floor(y / CELL)
    local best_name: string? = nil
    local best_score = math.huge
    for ox = -1, 1 do
        for oy = -1, 1 do
            local bucket = g[cell_key(cx0 + ox, cy0 + oy)]
            if bucket ~= nil then
                for j = 1, #bucket do
                    local idx = bucket[j]
                    local tier = PLACES[idx + 1] :: number
                    local dx = x - (PLACES[idx + 2] :: number)
                    local dy = y - (PLACES[idx + 3] :: number)
                    local d2 = dx * dx + dy * dy
                    local lim = if tier == 1 then (35.0 * 35.0) else (28.0 * 28.0)
                    if d2 <= lim and math.abs(z - (PLACES[idx + 4] :: number)) <= 16.0 then
                        local score = math.sqrt(d2) + (tier - 1) * 6.0
                        if score < best_score then
                            best_score = score
                            best_name = PLACES[idx] :: string
                        end
                    end
                end
            end
        end
    end
    return best_name
end

-- Verified GTA VI 1.0.2.1 interactive scenario hashes (ragetools/vi-data scenarios.json)
Data.SCENARIO_ACTIVITY_BY_HASH = {
    [0x80FC0E31] = "Working Out",
    [0xD77C16E4] = "Working Out",
    [0xA3C2DB8B] = "Working Out",
    [0x0F6B742E] = "Working Out",
    [0x01273D3F] = "Working Out",
    [0xEC7A3741] = "Working Out",
    [0x5536868D] = "Working Out",
    [0x81BDCA66] = "Working Out",
    [0x39A613EC] = "Working Out",
    [0x895F59EF] = "Working Out",
    [0xAAD69EFE] = "Working Out",
    [0x6CD56DAA] = "Working Out",
    [0x924F0761] = "Working Out",
    [0x8EC5546E] = "Working Out",
    [0x6E9FDFF8] = "Working Out",
    [0x77B9218D] = "Working Out",
    [0x77702E02] = "Working Out",
    [0xE8E1BA72] = "Working Out",
    [0x6327F410] = "Working Out",
    [0xF3D744AD] = "Working Out",
    [0x50185161] = "Working Out",
    [0x5D9AAF26] = "Working Out",
    [0xEE1E4403] = "Working Out",
    [0x16B31DDD] = "Working Out",
    [0xCE5D1B62] = "Working Out",
    [0xAE721438] = "Working Out",
    [0x1C1FF1BA] = "Working Out",
    [0xF468EA13] = "Working Out",
    [0x66013227] = "Working Out",
    [0xF923C1BB] = "Working Out",
    [0x21DB11A2] = "Working Out",
    [0x71B2E70E] = "Working Out",
    [0x72CD03E6] = "Working Out",
    [0x281E9F1E] = "Working Out",
    [0x65591ABB] = "Working Out",
    [0xD9FB3C93] = "Working Out",
    [0xB16F0A09] = "Working Out",
    [0x3C488CD6] = "Working Out",
    [0x79245B1C] = "Working Out",
    [0x30CF8238] = "Working Out",
    [0x3E3AA593] = "Working Out",
    [0xCA0D442A] = "Working Out",
    [0xEF7C9ECA] = "Doing Yoga",
    [0x49A7A885] = "Meditating",
    [0x9BD450A8] = "Fishing",
    [0x48B57901] = "Fishing",
    [0x34F5D032] = "Fishing",
    [0xF37E3366] = "Playing Basketball",
    [0xF9BC476C] = "Playing Golf",
    [0xD74B1EF9] = "Playing Golf",
    [0xC7D108B4] = "Playing Golf",
    [0x15D77D4C] = "Playing Golf",
    [0xA16BAC02] = "Watching TV",
    [0x2ED39A75] = "Watching TV",
    [0x5932996B] = "Watching TV",
    [0x40AE8C07] = "Watching TV",
    [0x3265F0F6] = "Watching TV",
    [0xC5F1A2A9] = "Watching TV",
    [0x988BA86E] = "Watching TV",
} :: { [number]: string }

Data.WATCHTV_SCENARIO_HASHES = {
    0x40AE8C07, 0x3265F0F6, 0xC5F1A2A9, 0xA16BAC02, 0x2ED39A75, 0x5932996B, 0x988BA86E,
}

Data.SOFA_SCENARIO_HASHES = {
    0xC130D174, 0xADAF4F1A, 0x2D54E64B, 0x0735256D, 0x33E40AC8, 0x1E350B55, 0xEB007357,
}

type AnimDictEntry = { dict: number, clips: { number } }
type LabeledAnimEntry = { label: string, dict: number, clips: { number } }

local function build_anim_entries(groups: { { any } }): { AnimDictEntry }
    local out: { AnimDictEntry } = {}
    for _, grp in ipairs(groups) do
        local dlist = grp[1] :: { number }
        local chashes = grp[2] :: { number }
        for _, dh in ipairs(dlist) do
            table.insert(out, { dict = dh, clips = chashes })
        end
    end
    return out
end

Data.GYM_WORKOUT_ANIMS = build_anim_entries({
    { { 0xAFD243DB }, { 0x3009709B, 0x93AE4783, 0xB0F8BB36, 0x97BD559A, 0x561E1548, 0x36B511A7, 0xD9701CED, 0x94AB1304, 0x05DBA28B, 0xDCDCEA3A } },
    { { 0xF86BC829 }, { 0x05075805, 0x90657B67, 0xBB0525E2, 0x5055E0AD, 0x4C6A21ED, 0x599E3715, 0xAFC8B4FE, 0x6A809D5B, 0xE0FAB660, 0xAA9CC9A5, 0x07BD3265, 0x638D69B0, 0x5E148D1A, 0x7A0444F9, 0xA8B045D6, 0x831C7AAB, 0x69861F2A, 0xF7883B30, 0xA47F7A0C, 0x17D6E0B1, 0x96D3F896, 0xACAAA437, 0xF2B1FC76, 0x566B43E7, 0xEB98980B, 0x189571FC, 0x7582E13F, 0xE69EC375 } },
    { { 0xA315A05F }, { 0x1C9EAFF3, 0xC70A08FF, 0xB5B07D9F, 0x70880D0B, 0x6FB0A5E4, 0x5554DB23, 0xFFC1F05E, 0x9B994677, 0x6C2EAEA4, 0x8806DFAA, 0x54E9C6D3, 0xDB39E589, 0x6419ACD2, 0x51217D0C, 0x4A1478C1, 0xD1A6D1B8, 0x5AFF2209, 0xFA2C1F5C, 0xA23D038E, 0xC812E121, 0x126C6452, 0xC1FA8E95, 0xDBA827E6, 0x97CC518B, 0x37D523EB, 0xB31B37DE, 0x10B1340D, 0x2DE0418B, 0x6AEA027B } },
    { { 0xD9C825F5 }, { 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0x54E9C6D3, 0xDEBB83ED, 0x83871D02, 0x27ACE305, 0x09607CD1, 0x8525A0C3, 0x5613745A, 0xFD95A2BF, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0x7EED1C83 }, { 0x5BE14B10, 0x426EE0EB, 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0xEEF3E4F8, 0x4BEC816D, 0xB80AC13A, 0x27ACE305, 0xDBA827E6, 0x7C255418, 0xB31B37DE, 0x6AEA027B } },
    { { 0xB2FE1608 }, { 0x5BE14B10, 0x426EE0EB, 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xF69B0FBB, 0xD0B0AC9C, 0x62E15C1B, 0x6A52D5C8, 0xC149F671, 0xBE601BBF, 0xA39D816A, 0xDA3DFFCF, 0x27ACE305, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0x4F082F2D }, { 0x7F28F8BF, 0x3FC53D5F, 0x3ADB5EE5, 0xB64184AD, 0x88F31CAB, 0xCC54832E, 0xA60251AC, 0xA15035BD, 0xBBFA0C8F, 0x79ED34CB, 0x8A80C169, 0x8FDBBAD4, 0x6F12B130, 0x539354FD, 0xA04CADF6, 0xEDA40596 } },
    { { 0xE923B468 }, { 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xEE1D9FF5, 0xC8F5CCBF, 0xD0B0AC9C, 0x62E15C1B, 0xC02AC4E1, 0xD2062056, 0x06A571C7, 0x4BEC816D, 0x54E9C6D3, 0xDABACD20, 0xDEBB83ED, 0x27ACE305, 0xDBA827E6, 0xB31B37DE, 0x6AEA027B } },
    { { 0xEAB2B570 }, { 0x6E2EC5E1, 0x29DB7136, 0x1AE9A08A, 0x81CCDC78, 0xDDE2DA15, 0x754E8883, 0x27196FB5 } },
    { { 0xACA1FDD1 }, { 0xECA3A458, 0xF4C5A2C0, 0xD181B31E, 0x70880D0B, 0xD0FB0320, 0x4157791B, 0x9DECB044, 0x9B994677, 0x593744EF, 0xFC58671D, 0x9602E793, 0x8806DFAA, 0x54E9C6D3, 0xDEBB83ED, 0x796E51E9, 0x33574D29, 0x9A904166, 0x73A99432, 0x18851790, 0x77208569, 0x8EFAB12C, 0x427F4F16 } },
    { { 0x8B99DC44 }, { 0xD0B0AC9C, 0x4AD3DC3C, 0xB4E4450C, 0x06A571C7, 0x743C9F29, 0x8545D6CE, 0xD402994F, 0x744BF8F0, 0xCD4537FA, 0x595B77FE } },
    { { 0x3F901383 }, { 0xEE1FCD51, 0x751FB79A } },
    { { 0x6E380B92 }, { 0xA7B9F2B2, 0xE4B4DBEA, 0xFDEBA6BB, 0xEFD2A505, 0x28883014, 0xEA1AD177 } },
    { { 0xE015432F }, { 0x60939C6C, 0xDA40401A, 0x7D94902A, 0x999408A0, 0x461B08BC, 0xBE5BD3B6, 0xD612ADA3, 0x3D167065, 0x4B8AE0F8, 0x9ED44B65, 0xD873F1FA, 0xB96469C4, 0xFC58671D, 0x6C2EAEA4, 0x9602E793, 0xFB9FB513, 0x8806DFAA, 0xE23495D9, 0x751FB79A, 0xFEAF9864, 0xD0DA40AD, 0xD39B3451, 0x796E51E9, 0xC5319C24, 0xA06C2263, 0xCEF12644, 0x43F17AD4, 0x18851790, 0x912E41FE, 0xB31B37DE, 0x8EFAB12C, 0x650F0B4B } },
    { { 0xA52E6166 }, { 0xC2D476BD, 0x140D4576, 0xD248B21E, 0x68A0FF6D, 0xCE278521, 0x2E213565, 0x6A65850B, 0x7C6796B3, 0x4440B3C4, 0x6CBA9B9F, 0xA92B4009, 0x412C37C4, 0xEE5B611E, 0x9442EA4D, 0x00DA866C, 0xE191ACBF, 0xF7487672, 0x15902266, 0x3ADB5EE5, 0xB64184AD, 0xB4451EBD, 0x3AD99E8D, 0x88F31CAB, 0xCC54832E, 0xA60251AC, 0xA15035BD, 0xBBFA0C8F, 0x79ED34CB, 0x8A80C169, 0x8FDBBAD4, 0x7CC8D4F6, 0x822752FB, 0x6F12B130, 0x539354FD, 0xA04CADF6, 0xEDA40596, 0xB64F9A5E, 0x206789E7, 0xE393E34B, 0x8097C204, 0x00578140, 0x8F4D4F2C, 0xD8A6A36E, 0x2216194A, 0xA819E295, 0xA637E461, 0x4352B5A8, 0x1D081D5C, 0x77A9C46E, 0xEACD897D, 0x27987FBB, 0x77432DE8, 0x989D94F4, 0x4CECBAB1, 0x35571BE2, 0x44435931 } },
    { { 0x8E3C711D }, { 0xEF9F5D93, 0x62E15C1B, 0x54E9C6D3, 0x0A2BCF0C, 0xB80AC13A, 0xF4EB2F56, 0xD39B3451, 0xE0522B79, 0x4CA80C66, 0xD06FD756, 0x8F9D48BE, 0xE663A828, 0x4D196DE8, 0x2DCBE53D, 0xDFA0DF75, 0x2DB57444, 0x11BB035C, 0x70BAFD66 } },
    { { 0x77DABF58 }, { 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0x54E9C6D3, 0x83871D02, 0x27ACE305, 0xB31B37DE, 0x6AEA027B } },
    { { 0x900F042F }, { 0x5BE14B10, 0x426EE0EB, 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0xA2C0E168, 0x62E15C1B, 0xB4B55549, 0xEFC26D7B, 0x83871D02, 0x27ACE305, 0x126C6452, 0xDBA827E6, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0x73653E65 }, { 0x5D620C6C } },
    { { 0x51F8F467 }, { 0x67B008ED, 0x508002FE } },
    { { 0x0B8B6388 }, { 0xAA58F156, 0x2E8611D7, 0xD0B0AC9C, 0x622BCDC9, 0x047ECB23, 0x62E15C1B, 0xD42BFFBA, 0x54E9C6D3, 0x28ABEC7C, 0xB80AC13A, 0xFAA62169, 0x763B4458, 0x4D196DE8, 0x33F9207D, 0xEFC26D7B, 0xB35A1BE5, 0x1573FCE2, 0xFC0C6FB0, 0xFE3AAC38, 0xD3A6C5BE, 0x8160A016, 0x370FEADB, 0xCF412FB4, 0x380E9BCA, 0xA25DA708, 0xC942C518, 0x3ABD8DD9, 0x4E5A5F9C, 0x95900B0A, 0x22F1A8E7, 0xB4A8FCD8, 0x60B2C59A, 0xFBA1D6E6, 0xCD117C6D, 0x2F17B651, 0x81562D90, 0x535F95BA, 0x52748902, 0x945B67DD, 0xD5246D07, 0x4179527E, 0x93CBBB2E, 0x06E4CCF9, 0x3EC694A1, 0x3707A55C, 0x1315CFDD, 0x67998654, 0xF93DCCC9, 0xAA859896, 0x1DCEAFD6, 0x9D7F8E41, 0x388A4A51, 0x6F4BBADC, 0x7068FA38, 0x64AE905C, 0x8EB18732, 0xCC520B81, 0x107E4FEB, 0x09C25272, 0x92BE887F } },
    { { 0x6F344AF7 }, { 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0x54E9C6D3, 0x83871D02, 0x27ACE305, 0xDBA827E6, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0x470792D6 }, { 0x5BE14B10, 0x426EE0EB, 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0x54E9C6D3, 0x83871D02, 0x27ACE305, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0x8603467A }, { 0x5D620C6C, 0x829578D5 } },
    { { 0x674B5C0E }, { 0x18B523B0, 0xAEBAD5ED, 0x8658AE0C, 0x7004249B, 0x1236D64C, 0x4FA6D143 } },
    { { 0xDFB5584D }, { 0x5BE14B10, 0x426EE0EB, 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0xB4B55549, 0x888DCE29, 0xDF094EEF, 0x0FD5A893, 0xFEAF9864, 0xEFC26D7B, 0x27ACE305, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0x415677A7 }, { 0x88F31CAB, 0xCC54832E, 0xBBFA0C8F, 0x79ED34CB, 0x6F12B130, 0x539354FD, 0xE5046E78, 0x09A81EB9, 0xE8D6246F, 0x6E9AD82A, 0xBD6265AF, 0x40E60D00 } },
    { { 0x48EA8961 }, { 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0x5F42E855, 0xF6F9BF50, 0x430B4A26, 0x3AE14989, 0x62E15C1B, 0x51DE2D04, 0x6350414B, 0x6D1F00B5, 0x5B37D22B, 0x54E9C6D3, 0x9492E62D, 0x1594EEEC, 0x5FA9653F, 0x56A8B957, 0xDABACD20, 0xDEBB83ED, 0x27ACE305, 0xB31B37DE, 0x6AEA027B } },
    { { 0xC6343ACD }, { 0x5BE14B10, 0x426EE0EB, 0xCDCCA153, 0x6220FF94, 0x30AA0618, 0xB70B634B, 0xD0B0AC9C, 0x62E15C1B, 0x6A52D5C8, 0x62D86F86, 0x54E9C6D3, 0xB80AC13A, 0x01480A4A, 0x27ACE305, 0x126C6452, 0xDBA827E6, 0xB31B37DE, 0x10B1340D, 0x6AEA027B } },
    { { 0xF263F8CE }, { 0xF3CBB3E1, 0xBBD5B37F, 0xA820DFD0, 0x2BD0ECBF, 0x323A43D4, 0xF083A445, 0x1926FCC3, 0xDBB82D15, 0xC6CC8351, 0x3009709B, 0x93AE4783, 0xF8014E55, 0x6419ACD2, 0x36997598, 0xE88A1B9F, 0x48DE4A65, 0xB0AD0204, 0x561E1548, 0x36B511A7, 0x7938FAFA, 0x5A635F36, 0xDD477FF5, 0x1F670612, 0x4D196DE8, 0xBACE4C74, 0x796E51E9, 0x1D0B67B4, 0xC5319C24, 0x8AA22246, 0x5EBEAC3A, 0x25450424, 0xD9701CED, 0x94AB1304, 0xF14C0166, 0xA4A4C5F6, 0x3C2646AC, 0x08BC8F76 } },
    { { 0xE5B1EF64 }, { 0x96612073, 0xC20C542B, 0x6D304604, 0x631CD5F1, 0x6B5E913C, 0x8EF2D783, 0x7B82EBA5, 0x752F244C, 0x9FB5F177, 0xD56A1059, 0xBF5D82CF, 0xE107A3AE, 0x05F63123, 0x60484504, 0xF1675B2F, 0x078BE8BB, 0x59889906, 0x98E7562F, 0x31BB6E03, 0x6A8E8066, 0x5829874B, 0x4E6C91ED, 0xD423A568, 0x7E5DDA74, 0x5CC06DBC, 0xE191A71C, 0x93A8D9A9, 0xBE9586AE, 0x7091B0A2, 0xD14CB598, 0x4CE875FF, 0xAD5831E9 } },
    { { 0xC63D87E1 }, { 0x06BCB3FE, 0xEED62018, 0xCA4502BA, 0xD66540EA, 0x0194EB10, 0x1C23EB59, 0xF0D71DC4, 0xD5305B6F, 0xF6669538, 0x7AB81C9E, 0x5616B96E, 0xE420EB45, 0xCDFE06D5, 0x390101C3, 0xC3A300A9, 0x0439A80D, 0xE794C9FC, 0x67E89CB0, 0xA5AB0B29, 0xA28B7561, 0x48CCDF16, 0x36D3DE62, 0x71AE1EE1, 0xAE218277, 0xA824B2D1, 0xCF37B023, 0x94790E48, 0x20C89296, 0x4CEE7972, 0x8DE399D0, 0x7ABECD86, 0x96652A4E, 0x37FD4CEA } },
    { { 0x24D4E43D }, { 0xBC264A82, 0x24ED08D8, 0xAF9BB880, 0xEF0416AD, 0x54473C76, 0x9D3710B2, 0x3A3F6260 } },
    { { 0x3254B6B4 }, { 0xFA84C3FC, 0xBC264A82, 0x24ED08D8 } },
    { { 0xAF9CC418 }, { 0xF580D42F, 0x692085F3, 0xA3EED520, 0xCAB6F877, 0x3E6A72B9, 0x349FFB5E, 0x0C84ACC8, 0x4DFE9D39, 0x39CBF242, 0x7DEC5335, 0xEA73C7BC, 0x510341EF, 0x6049629F, 0xAC5B1029, 0xA0653F9D } },
})

Data.PUNCHING_BAG_ANIMS = build_anim_entries({
    { { 0xD93FA6D4 }, { 0x624C4729, 0x3BA4B0A5, 0x26575C3B, 0xA8AD548D, 0xEBD6B822, 0xBAA555C0, 0xC86BF14D, 0x8816F93A, 0x763678CE, 0x2368F452, 0x2697C3E6, 0xF15A1BA4 } },
    { { 0x6D82A77C }, { 0xE50A26B4, 0x4EEC67C2, 0x4C71D6A8, 0x7ED43B6C, 0x46562119, 0x6A4ADF68, 0xA00181B7, 0xC92F47B3, 0x30372DDC, 0xE8DBBE33, 0xEECAE336, 0x7FF17AC7, 0xCA7B7505, 0x8FDE1046, 0x03338BBA, 0x84480DE5, 0xE3320357, 0x1206E100, 0x045D45AD, 0xA6E9BF40, 0x58FDE340, 0x5ABF121B, 0xC175C8DC, 0x249EB19A } },
})

local interaction_anims: { LabeledAnimEntry } = {}
do
    local raw_interactions: { { any } } = {
        { "Getting a Tattoo", { 0x0A532618 }, { 0x5D2CD1EE, 0x460E599F, 0xDC025860, 0xF57E735F, 0xC7355BC8, 0x754051BC, 0xAFBD9F29, 0xC905BDEE } },
        { "Getting a Tattoo", { 0x72A41735 }, { 0xE82C2573, 0xEFA19CC3, 0xDC025860, 0xF630675A, 0x17922BC1, 0xD0357F3D } },
        { "Getting a Tattoo", { 0x7B22B124 }, { 0x4EB3040B, 0x4E8BF6A3, 0x90808CF7, 0xDF242DEC, 0x83086DB2, 0xA95F2CCA, 0x84BA739B, 0x5E511E7A, 0xB05CBD0D, 0xB4FE513A, 0x32B732B2, 0x49C51981, 0x5A0D9736, 0x9B9C583C, 0x6AFE77FA, 0x6E67E024, 0x65A52751, 0xCB949B75, 0x8EF35285, 0xF3F01D41, 0xA095E689, 0x00123378, 0x3635FF8F, 0x85454C9A } },
        { "Getting a Tattoo", { 0x320C4FF9 }, { 0xE9E9F84C, 0xBCCD9698, 0xA1292A81, 0xAC79333E, 0x1988FC22, 0x84FD8DF9, 0xA59DFA2C, 0xC9ABA8CF, 0x8E7B813A, 0xFB4F3477, 0xE1238F9E, 0x194B8A14, 0x08622A80, 0xEAD6C8EF, 0xAC586E81, 0xEFF9E58A, 0x57A7419C, 0x51C28448, 0x4884EC78, 0x8F0CDD06, 0x077F8346, 0xAB9D68C8 } },
        { "Getting a Tattoo", { 0xF774B219 }, { 0x2626D19F, 0x4373D070, 0x7D5EB0AE, 0x09FEF747, 0xF46E3AF8, 0x8EDBCD04, 0xA2FD685E, 0x2F279CC2, 0xA7D32B0C, 0xC0E0656E, 0x9D9D47BF } },
        { "Getting a Tattoo", { 0xF98B6FA8 }, { 0x76E5DFC9, 0x8FC74BE5, 0xC05CC5A8, 0xC31DDF2D, 0xC905BDEE, 0xD31AEF08 } },
        { "Getting a Tattoo", { 0x04C245AA }, { 0x996827CD, 0x1D56AF35, 0xB43052D1, 0xD1A95C8E, 0x007FCDB7, 0x3D65384F, 0x387BE572, 0x7CA057A1, 0xC33F4646, 0xF590971D, 0xFF82BD51, 0x8D449045, 0x6FF714D4, 0x43D3726C, 0x1F62490C, 0xC0839A87, 0xDF6A96DD, 0xC88468D4, 0xC42143D4, 0xB12340D8, 0xD2D20EC2, 0xA36FE04B, 0x08B0582B, 0x020954C7, 0xAD6FEEA0, 0x64B436D3, 0x4FC0D129, 0xAAD90576, 0x5C8005ED, 0x87A8B6F9, 0x7080F639, 0x8442F5BF, 0x31A97612, 0xF79A4949, 0xB8A5FF53, 0x3BF18A62 } },
        { "Getting a Tattoo", { 0x76DABDEA }, { 0xD85167FF, 0xEFF9E58A, 0xE77DCD61, 0x76E5DFC9, 0x3A2E80DC, 0x3C7DB6B2, 0xCFDF38CE, 0x89517645, 0xE653DAA9, 0x68B24231, 0x905DFE86, 0x7D830B64, 0x35677BCE, 0xB7FE943C, 0x077F8346, 0xA76515F6 } },
        { "Getting a Tattoo", { 0x8EDCEEA3 }, { 0x1189F2EB, 0x3D3AD931, 0x25A8C5BD, 0x0872D2A7, 0x76E5DFC9, 0x882DBEB3, 0x05263546, 0x65648511, 0xB19CD69C, 0x8F1C84E9, 0xB02884B6, 0x15EFC2FD } },
        { "Getting a Haircut", { 0x50EF5A97 }, { 0x8F4AFCE7, 0xDBC785B2, 0xDC025860, 0xF630675A, 0x17922BC1, 0xD0357F3D, 0xCF38DE3E, 0x73E5E9E5, 0xC05CC5A8, 0xC31DDF2D, 0xC905BDEE, 0xD31AEF08 } },
        { "Getting a Haircut", { 0x3A1050DB }, { 0xDBD6C6BD, 0xC3E395CA, 0x26901BF4, 0x9D5448B5 } },
        { "Getting Nails Done", { 0x9F316A49 }, { 0xD477217F, 0x1CA14BEB, 0x0F9ACE3E, 0xFF50B83B, 0x22E5112E, 0x4227AF13, 0x6AF7F01E, 0xD914EEF1, 0x80426966, 0xA7D1FE62, 0xDD0FDFD8, 0xF6EEE07B } },
        { "Getting Nails Done", { 0x22010DEF }, { 0x0CF758BF, 0xB5E8F51D, 0x812EA0C7, 0x3EF0D1DA } },
        { "Shopping for Clothes", { 0x3A1C91C7, 0xF65A31CA, 0xBBD8D281, 0x58FB803F, 0xD2C33EB4, 0xDCA76B81, 0xCF2E5F95, 0x3431D5AB }, { 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0x570C27B8, 0x965F7A2E }, { 0x7A0C4863 } },
        { "Shopping for Clothes", { 0x799B04AA, 0xA760BD5A }, { 0x46942ED6, 0x48A6CBFC, 0x5430B3CE, 0xC11BD09C, 0xC967110B, 0xFAEB9619, 0x94DD3B6C, 0x7A0C4863 } },
        { "Shopping for Clothes", { 0x7759048E, 0x3AA8B1D8 }, { 0x78C574D5, 0x21E3C2C3, 0x744D0B3B, 0xBC22DBC6, 0x7BD881C8, 0xC45D40CD, 0x8B74ED3E, 0x19D131E6, 0x7A0C4863 } },
        { "Shopping for Clothes", { 0x7931A07E, 0x345C7C97 }, { 0x0968940E, 0x06DABA5F, 0x64087C17, 0x81420FD3, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0x796D3AFE, 0xF0EDC7C3 }, { 0x71C21326 } },
        { "Shopping for Clothes", { 0x93E0CF39, 0xDFDE550E }, { 0xF21216A8, 0x4209DD9A, 0x1B0509E0, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0xFB5A5AC7, 0xD4087A82 }, { 0xEA59A130, 0xFA54B8F4, 0x8811546F, 0x149B2B27, 0x4763104C, 0x7FFD72D8, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0x307ECE10, 0x359A83EF }, { 0x029BDEB0, 0xA76C91E8, 0xCEF17265, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0x175A86BC, 0x781AC462 }, { 0x6841A9F2, 0x738945DC, 0x4E73E401, 0x1DC2F406, 0x203ACC01, 0x056C1664, 0xBF199DAF, 0xF824E34E, 0x52CFA591, 0x6259A472, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0x5AE330E3, 0x37B7E4BD }, { 0x4E73E401, 0x1DC2F406, 0x7A0C4863 } },
        { "Shopping for Clothes", { 0x36DFFF6C }, { 0x44E21C90, 0x0FBB049A, 0x548B3D84, 0x8D3F63F9, 0x4628E6E8, 0xFFA84F5E, 0x23C03F5A, 0x9B74325E, 0xC5303B3A, 0x70B08292, 0x12E2F4CE, 0x804FBE5A, 0x91F2DB50, 0x998C35C9, 0xEFAA8BBA, 0xC2A65C7F, 0xA34B98C0, 0xD997051C, 0x03CE1DDC, 0xF2EF0CC1, 0x7A5E82FE, 0x8996A0DD, 0x7D381772, 0xBD1D1266, 0x3E2BF932, 0x588C689E, 0x0B98DD67, 0x5805B3E6, 0x795584A0, 0x838BC417, 0x2D301C83, 0xF2801C8E, 0xF63D7715, 0x3B1839DB, 0x78B62C2F, 0x5F56D4AB, 0x8A7FF65F, 0x25CF04A7, 0xDD6A4322, 0xD6E40098, 0xE76781AD, 0x41AB1623, 0xB35EE1F6, 0xAEAE692A, 0x107A2DEA, 0x41D2D03D, 0x167E59F2, 0xBC3C530D, 0xBA92B9DB, 0xC79CDB6A, 0x9849C70A, 0x44FCD3E4, 0x9CC0B4AC, 0x1C43F269, 0x5D498065, 0x6869B2F3, 0x3274EA71, 0xA08120C7, 0x24272C62, 0x14642246, 0x74FA5D71, 0x7AEFE76E, 0xC7DFB054, 0x14309059, 0x23E852D2, 0x952EFF2C, 0x63E968F4, 0x2614C551, 0x743CECCD, 0xF6DF2B33, 0x108C336C, 0x17EFA98B, 0x8994D7C4, 0xF8CA74DB, 0xA8DE7201, 0x082C1E4C, 0xF76A7ED6, 0x0BEB6A9F, 0x900F5FDD, 0x97174907, 0xCE784344, 0x92A33AF5, 0x504882A9, 0x5346A4AC, 0x606BA708, 0x08EA2230, 0x5F6576E1, 0xA3D29A81, 0xC5C153D1, 0xCFF2293E, 0x7F42535A, 0xDAA19874, 0x999575CB, 0x0D522E1D, 0x8078AC3B, 0xDD730864, 0xFFE93FD2, 0x27D9F4C6, 0x6E7DB78B, 0xA3DB7F68, 0xCDFF8943, 0xA3A4B48D, 0x5A8F8D3C, 0xCCBF2040, 0xB3BA1A37, 0x4ABCE01B, 0x230E4CEF, 0xCC1A1709, 0x1C4092FB, 0x525AAA6B, 0x840871B4 } },
        { "Shopping for Clothes", { 0x6CEB9375 }, { 0x44E21C90, 0x11ED4F8C, 0x128D6DFD, 0x6BDB0434, 0x994EF670, 0x51A3EBEB, 0x3D7892C8, 0x1CB1CDD4, 0xDA3C2F68, 0x35C2B034, 0xB1662F6F, 0x2499D1FE, 0xD2C8A43A, 0xED831293, 0x2E1412C2, 0xADAD70EC, 0x340269CB, 0x4140C5A5, 0x7B10BEA1, 0x946A632F, 0xA50FFDBA, 0x00DD103D, 0x9DFC9F02, 0x4BC46CAA, 0xEB7EB71C, 0xA54C086B, 0x47BFC88A, 0x870042FA, 0x18AC9702, 0xF2F81D55, 0x17F5DF9D, 0xDA6B01CA, 0x9786C338, 0xB1479E63, 0x139C183B, 0xB71CCA51, 0x9AF60532, 0xFD4EC2B3, 0x47AE1150, 0x529A9BD8, 0x3EB08191, 0x53F76429, 0x41EB3D32, 0xF0FE2F5D, 0x2B467E66, 0xB8BD0DC5, 0xA95402D3, 0x823EC5FB, 0xBB7E9929, 0xF33E7958, 0x2903EDBF, 0xA8668FDF, 0xD81AB583, 0xD477217F, 0xBDA87A2E, 0x43E462FF, 0xCF021BD2, 0x1CDDD6CF, 0x1793284A, 0xD8A0FB22, 0x51AA40D8, 0x448269F5, 0x7629376F, 0x262BF706, 0xCF920DF8, 0x028CE68F, 0x3A2C94CC, 0x622DDD3E, 0x9A2AD6B0, 0x28BB5D9C, 0xF286221B, 0x6DC5F770, 0x31323236, 0x2CD385BC, 0xBB66FDA5, 0x5F190730, 0xF1D0E788, 0xF92A99C9, 0x1AA9D293, 0x643553FE, 0xB01BEA7C, 0x3565B882, 0x0E9765BF } },
        { "Shopping for Clothes", { 0x1E0BCD89 }, { 0x44E21C90, 0x8539548D, 0xE15FA33C, 0xD005D336, 0x42560361, 0x77AF1883, 0x93013DBD, 0xC64250FE, 0x7A0C4863, 0x5461130C, 0x60A9DCFB } },
        { "Shopping for Clothes", { 0xE1122FEE }, { 0x44E21C90, 0x71C21326, 0x19D131E6, 0xAD75D931, 0x5461130C, 0x60A9DCFB, 0x0842DD95 } },
        { "Shopping for Clothes", { 0xD0E1B7A2 }, { 0xB842C68B, 0xD80D0ACB, 0x78467B1E, 0x9B88912F, 0xF1365363, 0x72928FE0, 0x2509D10C, 0xAD75D931, 0x7A0C4863 } },
        { "Shopping for Clothes", { 0xEFBE8811 }, { 0x36CF5203, 0x33CCADE0, 0xA762151D, 0x8AA1ECDD, 0xB0B475A2, 0xBD996A94, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Shopping for Clothes", { 0xF0EED07D }, { 0x8539548D, 0xE15FA33C, 0xD005D336, 0x42560361, 0x77AF1883, 0x93013DBD, 0xC64250FE, 0x7A0C4863 } },
        { "Shopping for Clothes", { 0x766BA9D1 }, { 0x954AC549, 0xA5E3667A, 0x2A026EB2, 0x8E84E9F9, 0xB28631FB, 0xA3D29494, 0xD598F820, 0xB842C68B, 0xD80D0ACB, 0x78467B1E, 0x9B88912F, 0xF1365363, 0x72928FE0, 0x2509D10C, 0xAD75D931, 0x7A0C4863 } },
        { "Shopping for Clothes", { 0xD3B03D1C }, { 0x36CF5203, 0x33CCADE0, 0x8AA1ECDD, 0xB0B475A2, 0xBD996A94, 0x7A0C4863, 0x847DC46C, 0x54B2EA3F } },
        { "Changing Clothes", { 0x783C2A28, 0x10AF9CEC, 0xE2154C45, 0xC3CC7D48, 0x5DC7FB9A, 0xCA69BB4C, 0x8136D937, 0xF479F1F5, 0x06B15CD9, 0x69D8DF29, 0x45641E28, 0x5C6A5D33, 0x5ABDBD65, 0xD1CC5201, 0xA5B99FFF, 0x23AF2484, 0x8D669E30, 0xDD8FF75C, 0xBA70B31D, 0x43F9153C, 0xD5FC31E0, 0x8FDA3511, 0xAC9C86AB, 0xBCE26673, 0xB612D1DC, 0x557D151F, 0xEC4B4D69, 0x6D0BB4AD, 0x443EB26B, 0x8B26B49A, 0x20F8717A, 0xDD356504, 0x7BDD0906, 0x393F64B9, 0xB6E0AF5E }, { 0x4297EC12, 0x8E7742EE, 0x64878D8A, 0x2C6C0FF5 } },
        { "Changing Clothes", { 0x1444A7CB }, { 0xE1D8E0B7 } },
        { "Changing Clothes", { 0x25AF8A5E }, { 0xC2BB4AFA } },
        { "Changing Clothes", { 0xE0E12B15 }, { 0xEE2004B8, 0x54AB6B24, 0x18C72DF1, 0x1E70CB01, 0x259E046A, 0x776ADFD7, 0xFD3A3B92, 0xCA584784, 0xC5CB67A5, 0x232CEE9D, 0x88FE839E, 0xD816FAC4, 0xBDDBB91B, 0xF61DE84E, 0xE83EA1CF, 0x12FAA0E7, 0x00CC65EA, 0xD1AC8B36, 0xCF30E846, 0x6A4EC3A4, 0x4F8831BE, 0x4DF33051, 0x91B4524D, 0x40BAEAF9, 0x4B4FB917, 0xC7D35F75, 0xBC56790C, 0x1FB8C1B2, 0xAF9FDBB9, 0x87A6FCF1, 0x25B39FAF, 0x0E6035CF, 0xBFAE722B, 0x0E227D87, 0x1A778151, 0x4D9804FB, 0xBC42E388, 0x1E3F7B2F, 0xF6DB789C, 0xE01DE2B9, 0x7BACA18B, 0x7FE27517, 0x5E9643FC, 0xA0629C9D, 0x0F2AD039, 0x94D414B0, 0xF6A3ADB2, 0x3DC273D2 } },
        { "In the Gun Locker", { 0xF938E996, 0x4B3DC20C, 0x01A7B78C, 0x1FABAFFC }, { 0x4AF104E4, 0xD65FE880 } },
        { "In the Gun Locker", { 0x67844BD3, 0x2F4270AC }, { 0x728E4B44, 0x209522EC, 0x8E7742EE, 0x2839F6AC, 0xF326D1C4, 0x2C6C0FF5, 0x9CCA0E32, 0x48E32CA7 } },
        { "In the Gun Locker", { 0x96CC59A9 }, { 0x8C3A16BD, 0xDE703CDC, 0x728E4B44, 0x71C21326, 0xD99BE0C7, 0xB79CD137 } },
        { "In the Gun Locker", { 0x461EF3A1 }, { 0x728E4B44, 0x209522EC, 0x71C21326, 0x8E7742EE, 0x2839F6AC, 0xF326D1C4, 0xF9674C90, 0xACB7B2F6, 0x7E40C6BA, 0x2C6C0FF5, 0x9CCA0E32, 0x48E32CA7 } },
        { "In the Gun Locker", { 0x65DCD2E4 }, { 0x728E4B44, 0x209522EC, 0x71C21326, 0x8E7742EE, 0x2839F6AC, 0xF326D1C4, 0x2C6C0FF5, 0x9CCA0E32, 0x48E32CA7 } },
        { "In the Gun Locker", { 0x2F5AB70C }, { 0x728E4B44, 0x209522EC, 0x71C21326, 0x8E7742EE, 0x2839F6AC, 0xF326D1C4, 0xACB7B2F6, 0x7E40C6BA, 0x2C6C0FF5, 0x9CCA0E32, 0x48E32CA7, 0xDB7838D0, 0x2443D50A, 0x234BDD33 } },
        { "In the Gun Locker", { 0x4BED63CE }, { 0x728E4B44, 0x209522EC, 0x71C21326, 0x8E7742EE, 0x2839F6AC, 0xF326D1C4, 0xF9674C90, 0xACB7B2F6, 0x2C6C0FF5, 0x9CCA0E32, 0x48E32CA7, 0xDB7838D0, 0x2443D50A, 0x84D0AB38, 0x234BDD33 } },
        { "In the Gun Locker", { 0x46F065F5 }, { 0x728E4B44, 0x209522EC, 0x71C21326, 0x8E7742EE, 0x2839F6AC, 0xF326D1C4, 0xF9674C90, 0x3BB540DD, 0x2C6C0FF5, 0x9CCA0E32, 0x48E32CA7, 0xDB7838D0, 0x2443D50A, 0x234BDD33 } },
        { "In the Gun Locker", { 0xF2C54FE0 }, { 0x728E4B44, 0x209522EC, 0x8E7742EE, 0xF326D1C4, 0x418C539B, 0x2C6C0FF5, 0x48E32CA7 } },
        { "Refueling", { 0xDA94B61C }, { 0x3F95649B, 0x4F167F17, 0xBA434C4B, 0x1415C6FD, 0x98722219, 0x35CF0EEA, 0x484F9AF0, 0x0AFCD915, 0x043C4EEE, 0x09AC42EE, 0x9F016F3E, 0xD5A576E6, 0x1AC85BF6, 0x7A1EA4C4, 0xB084F910, 0xDF731C43, 0x1259E580, 0x9811DD93, 0x156FA3A4, 0x866F9796, 0x8D3F27F4, 0xD6737DB0 } },
        { "Refueling", { 0x2607DC4C }, { 0xFDCA237C, 0xB3E88AE5, 0x4CD76C57, 0x4A6AE540, 0x215CE7CF, 0x2D38590A, 0x5FD0E311, 0x4E12D42F, 0x27071FFC, 0xEB7A0FB4, 0x7682F103, 0x781CEC38, 0x85F3CBA7, 0x67944282, 0x7D9B3E03, 0x490F250B, 0xF4A954A8, 0x9F844E40, 0x956815FE, 0x2A3D256B, 0x180581F0, 0x193A0F13, 0xF9A23A78, 0xDCD6B7BF } },
        { "Refueling", { 0x3939C7BA }, { 0x2DDFE5FE, 0xB3EA8064, 0x6D64AAC2, 0x0DE5BD26, 0x616FBC4D, 0xBE34628A, 0xC6464819, 0x306CACB6, 0xB8D9EC20, 0xE234CC1D, 0x8007CBA6, 0x94115E36, 0xFA7B3B03, 0xB2DA3186, 0xA5D437A6, 0x651F1D7B } },
        { "At the Stash", { 0xF88F482A }, { 0x0D21A8B4, 0x3361119A, 0x7D4C3DCE, 0x7377BFD6, 0x0512D563, 0xA661B90B, 0x20278FFE, 0x3CA0211C, 0x478883AC, 0x52615F2E, 0x5F27063A, 0xEB500F7A, 0x0E3A8D40, 0x1621A690, 0x5B594F4A, 0x89A9C8E8, 0xC9BC7589, 0xF7388FD6, 0xB7B3468E, 0x961AFF61, 0x5346A4AC, 0xD477217F, 0x411BDE94, 0x4FD0BACC, 0xCE328DB0, 0x012A751E, 0x18B105DE, 0x4D0D7274, 0x32412542, 0xBF60E2D7 } },
        { "At the Stash", { 0x26FC9585 }, { 0xD9DD195A, 0x70393E7C, 0xF8C4D2A3, 0x50E74461, 0xB6F31CBD, 0x7EC14F2F, 0x227072CC, 0xD5C84B4D, 0x1375122F, 0xEEB378B9, 0x2A2EEF93, 0x6A391791, 0x740DAB42, 0x19E5AC54, 0xC3B42A1F, 0x4C964F76, 0xD155403C, 0x090C0487, 0xE33019E2, 0x2759131F } },
        { "At the Stash", { 0x472C6BC8 }, { 0x74764DAE, 0xAEF7F14F, 0x1D9C0FE8, 0x9E31E3BF, 0x192B5F36, 0xBABEF8A5, 0x1F247C43, 0x1867F35D, 0x363E27CC, 0x8221108B, 0xD93E51B4, 0x8296CC1A, 0x0C0D3F8D, 0xDAB73ADA, 0x10E863D2, 0x459DE027, 0x27E016B1 } },
        { "At the Stash", { 0xC4732101 }, { 0xF8F01152, 0x74764DAE, 0x9E31E3BF, 0xEA9E8C6C, 0xC4B16A48, 0x536E29F7, 0x8221108B, 0xD93E51B4, 0xDAB73ADA, 0x10E863D2, 0x282AA2B5, 0xA8A782A2, 0x4D7DA0B8, 0x8E188FB0, 0xF3193B4E } },
        { "At the Stash", { 0x3D7E7D76 }, { 0xA1C2482C, 0x92C879A3, 0x6440B8D6, 0xAB77B1E4, 0x9E31E3BF, 0x94CAFCAE, 0xAF34CEFF, 0x8221108B, 0xD93E51B4, 0x084495DF, 0x7790031B, 0xDAB73ADA, 0x459DE027, 0x27E016B1 } },
        { "Watching TV", { 0xDF6616BB, 0xD266842A, 0x02DCA299, 0x29D8E6EC, 0x9860ADD1, 0xACF2A862, 0x59CED529, 0x05BAB141, 0x9C645AA1, 0xEE8EAB89, 0xD9F2AD71, 0xA99D4ED3, 0x0B0CF314, 0xC22C1C12, 0x31FFCFD3, 0xE36456F0, 0x2FF80041, 0x16762753 }, { 0x2C6C0FF5, 0x64878D8A, 0x8E7742EE, 0x4297EC12 } },
        { "Watching TV", { 0xCF871ED7, 0xAA8DF9E7, 0x012385CD, 0x6939FFCF, 0x718372A7, 0xF6099DC2, 0xD6DEA33F, 0x57DEE40D, 0x6F113162, 0xFBB8898B, 0x50E09892, 0x3A7CB4E7, 0x55E53271, 0xAACFC6EC, 0xBC404D6E, 0x2FCC7145, 0xF97FAC3F, 0xA8AF4A70, 0x04BE1511, 0xBA0FECA3, 0x995453F3, 0xB679A4ED, 0x50F5A3ED, 0x6C61A51C }, { 0x44E21C90, 0xDCAF52CF, 0xCE6CB64A, 0xE58BA1FC, 0x9A9D0C20, 0x095B699B, 0x483BE753, 0x369043FC, 0xEB9FAE18 } },
    }
    for _, grp in ipairs(raw_interactions) do
        local lbl = grp[1] :: string
        local dlist = grp[2] :: { number }
        local chashes = grp[3] :: { number }
        for _, dh in ipairs(dlist) do
            table.insert(interaction_anims, { label = lbl, dict = dh, clips = chashes })
        end
    end
end
Data.INTERACTION_ANIMS = interaction_anims

-- Verified GTA VI 1.0.2.1 gym & home workout prop model names (hashed via vise.mm3_64 on load)
Data.WORKOUT_PROP_MODELS = {
    "prop_am_barbell_01a", "prop_am_barbell_01b", "prop_am_barbell_01c", "prop_am_barbell_03a",
    "prop_am_barbell_04a_anim", "prop_am_barbell_benchpress_castiron_01a", "prop_am_barbell_benchpress_urethane_01a",
    "prop_am_barbell_deadlift_castiron_01a", "prop_am_barbell_deadlift_urethane_01a",
    "prop_am_barbell_hipthrust_01a", "prop_am_barbell_hipthrust_urethane_01a",
    "prop_am_barbell_squat_castiron_01a", "prop_am_barbell_squat_urethane_01a", "prop_am_curl_bar_01a",
    "prop_am_dumbbell_01a", "prop_am_dumbbell_01b", "prop_am_dumbbell_01c", "prop_am_dumbbell_01d",
    "prop_am_dumbbell_01e", "prop_am_dumbbell_01f", "prop_am_dumbbell_01g", "prop_am_dumbbell_01h",
    "prop_am_dumbbell_01i", "prop_am_dumbbell_01j", "prop_am_dumbbell_01k", "prop_am_dumbbell_01l",
    "prop_am_dumbbell_01m", "prop_am_dumbbell_01n",
    "prop_am_weight_bell_01a", "prop_am_weight_bell_01b", "prop_am_weight_bell_01c",
    "prop_am_weight_bell_01d", "prop_am_weight_bell_01e", "prop_am_weight_bell_01f",
    "prop_am_weight_bench_01a", "prop_am_weight_bench_01b", "prop_am_weight_bench_01d", "prop_am_weight_bench_02a",
    "prop_am_incline_weight_bench_01a", "prop_am_upright_bench_01a", "prop_am_pullup_bar_02a",
    "prop_am_gym_treadmill_01a", "prop_am_exercise_bike_01a", "prop_am_lat_pulldown_01a",
    "prop_am_leg_press_01", "prop_am_stand_dips_01a", "prop_am_stand_squat_01a",
    "prop_am_gym_cable_machine_01a", "prop_am_gym_fly_machine_01a", "prop_am_leg_extension_01a",
    "prop_am_cross_trainer_01", "prop_am_gym_rack_power_01a", "prop_am_gym_rack_power_02a",
    "prop_am_weight_squat_01a", "prop_am_punching_bag_01a", "prop_am_punching_bag_01c", "prop_am_punching_bag_yardsale_01a",
}

-- Demo presets for testing RPC cards & screenshots (never persisted; vehicle_name resolved via vise.mm3_64 on load)
Data.DEMO_PRESETS = {
    {
        label = "Jason • Safehouse + Progress % (Full Logo)", short = "Jason",
        protagonist = "Jason", together = false, in_mission = false, paused = false, loading = false, in_vehicle = false,
        activity = "On Foot", region = "Vice Keys", x = -2351.7, y = -5527.5, z = 7.0,
        wanted_level = 0, clock_h = 14, clock_m = 20, speed_mph = 0, speed_kph = 0, icon_option = 1, show_progress = true,
    },
    {
        label = "Lucia • Banshee Chase (VI Logo, No Buttons)", short = "Lucia",
        protagonist = "Lucia", together = false, in_mission = false, paused = false, loading = false, in_vehicle = true,
        vehicle_name = "banshee", radio_station = "Flash FM", activity = "Driving", region = "Vice City",
        x = -488.0, y = 1252.0, z = 6.5, wanted_level = 3, clock_h = 22, clock_m = 45, speed_mph = 88, speed_kph = 142,
        icon_option = 2, hide_buttons = true, show_speed = true, show_radio = true,
    },
    {
        label = "Jason & Lucia • Mission + Character (Cover Art)", short = "Duo",
        protagonist = "Jason", together = true, in_mission = true, paused = false, loading = false, in_vehicle = true,
        vehicle_name = "tulip", activity = "Driving", region = "South Coast",
        x = -3066.5, y = -3686.2, z = 3.0, wanted_level = 0, clock_h = 21, clock_m = 15, speed_mph = 58, speed_kph = 93,
        icon_option = 3, show_character = true, show_progress = true, show_clock = true,
    },
    {
        label = "Shootout • Port Gellhorn (LarpCity Logo + 2 Buttons)", short = "Larp",
        protagonist = "Jason", together = false, in_mission = false, paused = false, loading = false, in_vehicle = false,
        in_shootout = true, activity = "On Foot", region = "Port Gellhorn",
        x = -6374.0, y = 3600.0, z = 12.0, wanted_level = 4, clock_h = 23, clock_m = 40, speed_mph = 0, speed_kph = 0,
        icon_option = 1, show_runner_logo = true, show_button_2 = true,
    },
    {
        label = "Boating • Airboat 09 (Leonida Keys Postcard)", short = "Keys",
        protagonist = "Jason", together = false, in_mission = false, paused = false, loading = false, in_vehicle = true,
        vehicle_name = "airgator", radio_station = "Vice City FM", activity = "Boating", region = "Vice Keys",
        x = -2450.0, y = -5950.0, z = 1.0, wanted_level = 0, clock_h = 17, clock_m = 30, speed_mph = 34, speed_kph = 55,
        icon_option = 5, show_clock = true, show_radio = true,
    },
    {
        label = "Radio • Listening Mode (Flash FM Logo)", short = "Radio",
        protagonist = "Lucia", together = false, in_mission = false, paused = false, loading = false, in_vehicle = true,
        vehicle_name = "banshee", radio_station = "Flash FM", radio_track_hash = 0xBC358BC2,
        radio_track_time = 48.0, radio_track_duration = 190.5, activity = "Driving", region = "Vice City",
        x = -488.0, y = 1252.0, z = 6.5, wanted_level = 0, clock_h = 19, clock_m = 20, speed_mph = 45, speed_kph = 72,
        icon_option = 5, listening_mode = true, radio_station_icon = true,
    },
    {
        label = "Basketball • Jason's House (Mono VI, No Buttons)", short = "Hoops",
        protagonist = "Jason", together = false, in_mission = false, paused = false, loading = false, in_vehicle = false,
        minigame = "Playing Basketball", weather_hash = 0x065B91AE, activity = "On Foot", region = "Vice Keys",
        x = -2351.7, y = -5527.5, z = 7.0, wanted_level = 0, clock_h = 16, clock_m = 15, speed_mph = 0, speed_kph = 0,
        icon_option = 4, hide_buttons = true, show_weather = true,
    },
    {
        label = "Wasted • Ambrosia (Postcard + 4 Stars)", short = "Wasted",
        protagonist = "Lucia", together = false, in_mission = false, paused = false, loading = false, in_vehicle = false,
        wasted = true, activity = "On Foot", region = "Ambrosia",
        x = -2700.0, y = 4050.0, z = 18.0, wanted_level = 4, clock_h = 2, clock_m = 10, speed_mph = 0, speed_kph = 0,
        icon_option = 5, show_character = true, show_clock = true,
    },
    {
        label = "JoySystem • Tenebrae Lux (Cover Art)", short = "Joy",
        protagonist = "Jason", together = false, in_mission = false, paused = false, loading = false, in_vehicle = false,
        minigame = "Playing Tenebrae Lux (JoySystem)", activity = "On Foot", region = "Vice Keys",
        x = -2351.7, y = -5527.5, z = 7.0, wanted_level = 0, clock_h = 20, clock_m = 30, speed_mph = 0, speed_kph = 0,
        icon_option = 3,
    },
    {
        label = "Playing Pool • Vice City (Postcard + Storm)", short = "Pool",
        protagonist = "Lucia", together = true, in_mission = false, paused = false, loading = false, in_vehicle = false,
        minigame = "Playing Pool", weather_hash = 0x7C1C4A13, activity = "On Foot", region = "Vice City",
        x = -500.0, y = -500.0, z = 6.5, wanted_level = 0, clock_h = 23, clock_m = 15, speed_mph = 0, speed_kph = 0,
        icon_option = 5, show_clock = true, show_weather = true,
    },
    {
        label = "Phone Call • Port Gellhorn (Full Logo)", short = "Phone",
        protagonist = "Lucia", together = false, in_mission = false, paused = false, loading = false, in_vehicle = false,
        on_call = true, activity = "On Foot", region = "Port Gellhorn",
        x = -6374.0, y = 3600.0, z = 12.0, wanted_level = 0, clock_h = 11, clock_m = 5, speed_mph = 0, speed_kph = 0,
        icon_option = 1, show_character = true,
    },
    {
        label = "Mod Shop • Customizing Banshee (Vice City)", short = "Shop",
        protagonist = "Jason", together = false, in_mission = false, paused = false, loading = false, in_vehicle = true,
        in_mod_shop = true, vehicle_name = "banshee", activity = "Driving", region = "Vice City",
        x = -488.0, y = 1252.0, z = 6.5, wanted_level = 0, clock_h = 18, clock_m = 10, speed_mph = 0, speed_kph = 0,
        icon_option = 5, show_clock = true,
    },
}

-- 6 native GTA VI phone app themes (618x1080 handset UI units; Raindrops is default)
Data.PHONE_THEMES = {
    -- 1: Raindrops (Default)
    {
        kind = "rain", bg = { 12, 8, 18, 1 }, gap = { 10, 7, 16, 1 }, top_fade = { 68, 44, 92, 0.55 },
        card = { 26, 18, 38, 0.58 }, card_sel = { 46, 30, 66, 0.72 }, border = { 252, 236, 248, 1 },
        card_danger = { 46, 18, 30, 0.64 }, card_danger_sel = { 68, 24, 38, 0.78 }, panel = { 18, 12, 28, 0.56 },
        ink = { 248, 246, 254, 1 }, muted = { 186, 174, 212, 1 }, accent = { 252, 142, 190, 1 },
        hdr_accent = { 252, 142, 190, 1 }, coral = { 255, 168, 118, 1 }, green = { 74, 226, 134, 1 },
        danger = { 255, 96, 112, 1 }, sw_on = { 64, 214, 128, 1 }, sw_off = { 46, 36, 62, 1 },
        sw_lock = { 36, 28, 48, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
    },
    -- 2: Dark
    {
        kind = "solid", bg = { 7, 8, 12, 1 }, gap = { 7, 8, 12, 1 }, top_fade = { 46, 54, 82, 0.58 },
        card = { 44, 50, 74, 1 }, card_sel = { 56, 64, 94, 1 }, border = { 255, 255, 255, 1 },
        card_danger = { 48, 28, 38, 1 }, card_danger_sel = { 66, 30, 42, 1 }, panel = { 24, 28, 42, 1 },
        ink = { 245, 247, 252, 1 }, muted = { 166, 174, 198, 1 }, accent = { 130, 216, 255, 1 },
        hdr_accent = { 248, 140, 186, 1 }, coral = { 255, 166, 110, 1 }, green = { 74, 226, 134, 1 },
        danger = { 255, 94, 106, 1 }, sw_on = { 64, 214, 128, 1 }, sw_off = { 24, 28, 42, 1 },
        sw_lock = { 32, 36, 50, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
    },
    -- 3: Light
    {
        kind = "solid", bg = { 241, 243, 247, 1 }, gap = { 241, 243, 247, 1 }, top_fade = { 255, 255, 255, 0.65 },
        card = { 255, 255, 255, 1 }, card_sel = { 248, 251, 255, 1 }, border = { 112, 174, 248, 1 },
        card_danger = { 255, 242, 244, 1 }, card_danger_sel = { 255, 234, 238, 1 }, panel = { 228, 232, 240, 1 },
        ink = { 28, 32, 42, 1 }, muted = { 108, 116, 134, 1 }, accent = { 46, 126, 224, 1 },
        hdr_accent = { 212, 62, 132, 1 }, coral = { 212, 102, 34, 1 }, green = { 30, 168, 84, 1 },
        danger = { 218, 46, 62, 1 }, sw_on = { 46, 190, 98, 1 }, sw_off = { 196, 202, 214, 1 },
        sw_lock = { 210, 214, 224, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
    },
    -- 4: Vice Sunset
    {
        kind = "backdrop", bg = { 15, 10, 28, 0.72 }, gap = { 20, 14, 34, 1 }, top_fade = { 185, 48, 128, 0.28 },
        card = { 40, 28, 62, 1 }, card_sel = { 56, 38, 86, 1 }, border = { 253, 138, 180, 1 },
        card_danger = { 52, 24, 38, 1 }, card_danger_sel = { 72, 28, 44, 1 }, panel = { 24, 16, 40, 1 },
        ink = { 250, 248, 255, 1 }, muted = { 178, 166, 208, 1 }, accent = { 255, 168, 118, 1 },
        hdr_accent = { 253, 138, 180, 1 }, coral = { 255, 168, 118, 1 }, green = { 74, 226, 134, 1 },
        danger = { 255, 92, 108, 1 }, sw_on = { 64, 214, 128, 1 }, sw_off = { 24, 16, 40, 1 },
        sw_lock = { 34, 24, 52, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
    },
    -- 5: Discord
    {
        kind = "solid", bg = { 30, 31, 34, 1 }, gap = { 30, 31, 34, 1 }, top_fade = { 88, 101, 242, 0.26 },
        card = { 43, 45, 49, 1 }, card_sel = { 56, 58, 64, 1 }, border = { 88, 101, 242, 1 },
        card_danger = { 52, 34, 38, 1 }, card_danger_sel = { 70, 36, 42, 1 }, panel = { 24, 25, 28, 1 },
        ink = { 242, 243, 245, 1 }, muted = { 154, 160, 170, 1 }, accent = { 126, 138, 255, 1 },
        hdr_accent = { 126, 138, 255, 1 }, coral = { 240, 178, 50, 1 }, green = { 35, 165, 90, 1 },
        danger = { 242, 63, 67, 1 }, sw_on = { 35, 165, 90, 1 }, sw_off = { 108, 112, 122, 1 },
        sw_lock = { 72, 75, 84, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
    },
    -- 6: Custom (user-uploaded 618x1080 wallpaper + crisp translucent rounded glass cards)
    {
        kind = "photo", bg = { 12, 12, 20, 1 }, gap = { 10, 10, 18, 1 }, top_fade = { 14, 14, 26, 0.68 },
        card = { 16, 16, 26, 0.76 }, card_sel = { 32, 32, 50, 0.86 }, border = { 252, 248, 255, 1 },
        card_danger = { 48, 18, 28, 0.78 }, card_danger_sel = { 70, 24, 36, 0.88 }, panel = { 14, 14, 24, 0.82 },
        ink = { 248, 250, 255, 1 }, muted = { 196, 202, 224, 1 }, accent = { 130, 216, 255, 1 },
        hdr_accent = { 252, 142, 190, 1 }, coral = { 255, 168, 118, 1 }, green = { 74, 226, 134, 1 },
        danger = { 255, 96, 112, 1 }, sw_on = { 64, 214, 128, 1 }, sw_off = { 44, 46, 62, 1 },
        sw_lock = { 32, 34, 48, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
    },
}

-- Dynamic Material-You-style accent palettes matched automatically to the user's custom wallpaper (1..12 hues + 13 monochrome)
Data.WP_ACCENTS = {
    { accent = { 255, 112, 148, 1 }, hdr_accent = { 255, 126, 160, 1 }, border = { 255, 164, 190, 1 }, sw_on = { 244, 82, 124, 1 }, card_sel = { 56, 22, 36, 0.86 }, top_fade = { 74, 22, 38, 0.52 } },
    { accent = { 255, 154, 96, 1 }, hdr_accent = { 255, 166, 112, 1 }, border = { 255, 190, 146, 1 }, sw_on = { 248, 128, 64, 1 }, card_sel = { 58, 30, 20, 0.86 }, top_fade = { 76, 36, 20, 0.52 } },
    { accent = { 252, 208, 92, 1 }, hdr_accent = { 255, 216, 112, 1 }, border = { 255, 226, 140, 1 }, sw_on = { 238, 184, 56, 1 }, card_sel = { 52, 42, 18, 0.86 }, top_fade = { 70, 54, 20, 0.52 } },
    { accent = { 168, 236, 96, 1 }, hdr_accent = { 180, 242, 116, 1 }, border = { 198, 246, 146, 1 }, sw_on = { 136, 214, 68, 1 }, card_sel = { 32, 48, 22, 0.86 }, top_fade = { 38, 64, 24, 0.52 } },
    { accent = { 88, 232, 146, 1 }, hdr_accent = { 104, 238, 160, 1 }, border = { 140, 244, 184, 1 }, sw_on = { 58, 210, 122, 1 }, card_sel = { 20, 48, 32, 0.86 }, top_fade = { 20, 62, 38, 0.52 } },
    { accent = { 72, 232, 192, 1 }, hdr_accent = { 92, 238, 202, 1 }, border = { 132, 244, 216, 1 }, sw_on = { 48, 208, 168, 1 }, card_sel = { 18, 46, 42, 0.86 }, top_fade = { 18, 60, 54, 0.52 } },
    { accent = { 82, 222, 250, 1 }, hdr_accent = { 102, 228, 255, 1 }, border = { 142, 238, 255, 1 }, sw_on = { 48, 198, 236, 1 }, card_sel = { 18, 42, 54, 0.86 }, top_fade = { 18, 56, 74, 0.52 } },
    { accent = { 106, 186, 255, 1 }, hdr_accent = { 126, 198, 255, 1 }, border = { 158, 212, 255, 1 }, sw_on = { 74, 158, 248, 1 }, card_sel = { 22, 38, 60, 0.86 }, top_fade = { 22, 48, 80, 0.52 } },
    { accent = { 142, 158, 255, 1 }, hdr_accent = { 158, 172, 255, 1 }, border = { 184, 194, 255, 1 }, sw_on = { 114, 130, 248, 1 }, card_sel = { 30, 32, 62, 0.86 }, top_fade = { 34, 38, 82, 0.52 } },
    { accent = { 192, 144, 255, 1 }, hdr_accent = { 204, 160, 255, 1 }, border = { 218, 184, 255, 1 }, sw_on = { 168, 112, 248, 1 }, card_sel = { 42, 26, 62, 0.86 }, top_fade = { 52, 28, 82, 0.52 } },
    { accent = { 238, 136, 248, 1 }, hdr_accent = { 244, 154, 252, 1 }, border = { 248, 180, 255, 1 }, sw_on = { 216, 104, 234, 1 }, card_sel = { 52, 24, 58, 0.86 }, top_fade = { 66, 26, 76, 0.52 } },
    { accent = { 255, 126, 192, 1 }, hdr_accent = { 255, 144, 202, 1 }, border = { 255, 174, 218, 1 }, sw_on = { 242, 96, 170, 1 }, card_sel = { 56, 22, 44, 0.86 }, top_fade = { 74, 24, 56, 0.52 } },
    { accent = { 222, 228, 242, 1 }, hdr_accent = { 234, 238, 248, 1 }, border = { 246, 248, 255, 1 }, sw_on = { 196, 206, 226, 1 }, card_sel = { 36, 38, 50, 0.86 }, top_fade = { 28, 30, 40, 0.56 } },
}

Data.PHONE_THEME_NAMES = { "Raindrops", "Dark", "Light", "Vice Sunset", "Discord", "Custom" }

Data.PRT_GROUP_FIELDS = {
    story = { "show_mission", "show_chapter", "show_progress", "show_character", "show_character_icon", "show_menu_state" },
    world = { "show_location", "show_precise_location", "show_activity", "show_vehicle", "show_wanted", "show_weather" },
    radio = { "show_radio", "radio_listening_mode", "radio_station_icon", "show_song_cover_art", "show_song_button" },
    icons = { "show_runner_logo", "show_button_1", "show_button_2" },
    extra = { "show_clock", "use_12h_clock", "show_money", "show_speed", "use_mph", "show_fps", "show_elapsed" },
}

Data.SETTINGS_PRESETS = {
    default = {
        show_mission = true, show_chapter = true, show_progress = false, show_location = true,
        show_precise_location = true, show_character = false, show_character_icon = true,
        icon_option = 1, use_official_app_id = false, show_runner_logo = false, show_activity = true,
        show_vehicle = true, show_menu_state = true, show_button_1 = true, show_button_2 = false,
        button_2_use_runner = true, show_wanted = true, show_radio = true, radio_listening_mode = true,
        radio_station_icon = true, show_song_cover_art = false, show_song_button = false,
        song_button_service = 1, show_clock = false, use_12h_clock = true, show_weather = false,
        show_money = false, show_speed = false, show_fps = false, show_elapsed = true, use_mph = true,
    },
    minimal = {
        show_mission = false, show_chapter = false, show_progress = false, show_location = true,
        show_precise_location = false, show_character = false, show_character_icon = false,
        icon_option = 1, use_official_app_id = false, show_runner_logo = false, show_activity = true,
        show_vehicle = false, show_menu_state = true, show_button_1 = false, show_button_2 = false,
        button_2_use_runner = true, show_wanted = false, show_radio = false, radio_listening_mode = false,
        radio_station_icon = false, show_song_cover_art = false, show_song_button = false,
        song_button_service = 1, show_clock = false, use_12h_clock = true, show_weather = false,
        show_money = false, show_speed = false, show_fps = false, show_elapsed = true, use_mph = true,
    },
    max = {
        show_mission = true, show_chapter = true, show_progress = true, show_location = true,
        show_precise_location = true, show_character = true, show_character_icon = true,
        icon_option = 5, use_official_app_id = false, show_runner_logo = false, show_activity = true,
        show_vehicle = true, show_menu_state = true, show_button_1 = true, show_button_2 = true,
        button_2_use_runner = true, show_wanted = true, show_radio = true, radio_listening_mode = true,
        radio_station_icon = true, show_song_cover_art = true, show_song_button = true,
        song_button_service = 1, show_clock = true, use_12h_clock = true, show_weather = true,
        show_money = true, show_speed = true, show_fps = true, show_elapsed = true, use_mph = true,
    },
    streamer = {
        show_mission = false, show_chapter = false, show_progress = false, show_location = true,
        show_precise_location = false, show_character = false, show_character_icon = true,
        icon_option = 1, use_official_app_id = false, show_runner_logo = false, show_activity = true,
        show_vehicle = true, show_menu_state = true, show_button_1 = true, show_button_2 = false,
        button_2_use_runner = true, show_wanted = true, show_radio = false, radio_listening_mode = false,
        radio_station_icon = false, show_song_cover_art = false, show_song_button = false,
        song_button_service = 1, show_clock = false, use_12h_clock = true, show_weather = false,
        show_money = false, show_speed = false, show_fps = false, show_elapsed = true, use_mph = true,
    },
}

Data.REGION_ANCHORS = {
    { name = "Ocean Beach", region = "Ocean Beach", x = 1650.0, y = 750.0, radius = 1050.0 },
    { name = "Washington Beach", region = "Washington Beach", x = 1250.0, y = 2350.0, radius = 1050.0 },
    { name = "Vice Beach", region = "Vice Beach", x = 123.0, y = -1632.0, radius = 1500.0 },
    { name = "Downtown Vice City", region = "Downtown Vice City", x = -500.0, y = -500.0, radius = 1200.0 },
    { name = "Vice City Coast", region = "Vice City", x = -1102.0, y = 790.0, radius = 1650.0 },
    { name = "East Vice City", region = "Vice City", x = -488.0, y = 1450.0, radius = 1500.0 },
    { name = "Waning Sands", region = "Waning Sands", x = 100.0, y = 3950.0, radius = 1150.0 },
    { name = "Ambrosia", region = "Ambrosia", x = -2700.0, y = 4050.0, radius = 1450.0 },
    { name = "Hamlet", region = "Hamlet", x = -2650.0, y = -3350.0, radius = 1100.0 },
    { name = "Watson Bay", region = "Watson Bay", x = -4950.0, y = -3400.0, radius = 1200.0 },
    { name = "Vice Keys", region = "Vice Keys", x = -2450.0, y = -5950.0, radius = 1300.0 },
    { name = "Vice Keys East", region = "Vice Keys", x = -1050.0, y = -5700.0, radius = 1250.0 },
    { name = "Vice Keys West", region = "Vice Keys", x = -5700.0, y = -6600.0, radius = 1650.0 },
    { name = "South Coast", region = "South Coast", x = -3067.0, y = -3686.0, radius = 1800.0 },
    { name = "Grassrivers", region = "Grassrivers", x = -4495.0, y = -1800.0, radius = 2400.0 },
    { name = "Port Gellhorn", region = "Port Gellhorn", x = -6374.0, y = 3600.0, radius = 2400.0 },
    { name = "Mount Kalaga", region = "Mount Kalaga", x = -2868.0, y = 6300.0, radius = 3200.0 },
}

Data.RADIO_STATION_BY_HASH = {
    [0xF3992334] = "AfroBank FM", [0xF2082835] = "Back Country Radio", [0x5869FB39] = "The Chamber 106.6",
    [0xE3D4F136] = "Circoloco Records Radio", [0xA9A65866] = "Cocoteo FM", [0xCBC02B72] = "Dirty South Classics",
    [0x6C585BEC] = "Emotion 98.3", [0x89290E4E] = "Flash FM", [0xBD3EE99F] = "Gloriana Blues Radio",
    [0xBD4F1E73] = "Honey FM", [0xEF31C3E4] = "Kaleidoscope FM", [0x1E46DD6F] = "Radio La Ola",
    [0x0D1D1DEF] = "Leonida Jazz Radio", [0xFD094486] = "Thrillbilly Mud Club Radio", [0x2D31AB60] = "Radio On-U",
    [0xCBECB4F9] = "Stockyard FM", [0x52D5C2C4] = "Symphony FM", [0x914C61B6] = "The Vault",
    [0xCBCA9AA8] = "The Wipe", [0xA7E557A1] = "VCRR", [0xF7AA5DA0] = "Vice City FM",
    [0xC93A6878] = "V-Rock", [0x8AA15692] = "WKTT", [0xACBC6409] = "Worldwide FM", [0x48548C26] = "Media Player",
}

Data.RADIO_STATION_BY_INDEX = {
    [0] = "AfroBank FM", [1] = "Back Country Radio", [2] = "The Chamber 106.6", [3] = "Circoloco Records Radio",
    [4] = "Cocoteo FM", [5] = "Dirty South Classics", [6] = "Emotion 98.3", [7] = "Flash FM",
    [8] = "Gloriana Blues Radio", [9] = "Honey FM", [10] = "Kaleidoscope FM", [11] = "Radio La Ola",
    [12] = "Leonida Jazz Radio", [13] = "Thrillbilly Mud Club Radio", [14] = "Radio On-U", [15] = "Stockyard FM",
    [16] = "Symphony FM", [17] = "The Vault", [18] = "The Wipe", [19] = "VCRR",
    [20] = "Vice City FM", [21] = "V-Rock", [22] = "WKTT", [23] = "Worldwide FM",
}

Data.PHONE_APP_BLOCK_CONTROLS = {
    0x4CF871D0,
    0x911CB09E, 0x0DC15ADD, 0x6319DB71,
    0x4403F97F, 0xB1DA5574, 0x05CA7C52,
    0xAD7FCC5B, 0x1AF81D9E, 0xA65EBAB4,
    0x65F9EC5B, 0x82A9B758, 0xDEB34313,
    0x43DBF61F, 0x37933367, 0xC7B5340A,
    0x308588E6, 0x22A3B800, 0x156F7119,
    0xFB56DD5B, 0x091178D0, 0x3D23549A, 0xEB4130DF, 0x1F8EEF84, 0x5418D8AB,
    0xD2EE3B1E, 0x82196002, 0x3ABBE990, 0xD25EFDCD, 0xDC264018, 0xDD833287, 0xD2C28BB4, 0xBE354011,
    0x68F04D71, 0x03136198, 0x7CDDBE3E, 0xA1A6ECB5, 0xEC186E99, 0x4FA6140C, 0xB5380F59,
    0x0F39B3D4, 0x972F8D1E, 0xE8342FF2, 0x580C4473, 0xF1301666,
    0xD9D0E1C0, 0x8FFC75D6, 0x65D24C98,
    0xB2F377E8, 0x215BD5F2, 0x72C288E6, 0xE30CD707, 0xDB096B85, 0x06052D11,
    0x7DCA9C75, 0xB73BCA77, 0xF19BE385, 0xF6BB7378, 0x424BD2D2,
    0xD0842EDF, 0xF78D7337, 0x1DFC62AF, 0x038AC8CF, 0x22E0F7E7, 0x9785CE13,
    0x9D2AEA88, 0x27568539, 0x8DDDC16E, 0xB28245D7,
}

Data.SPORTS_WEAPON_BY_HASH = {
    [0x2CB4FDBE] = "Playing Basketball", [0x665A20B5] = "Playing Basketball",
    [0xF71EAF88] = "Fishing", [0x0B7318B4] = "Playing Golf",
    [0x359273AB] = "Playing Tennis", [0xD5AC2328] = "Playing Volleyball",
    [0x056AB8BD] = "Playing Football", [0x19B78236] = "Playing Frisbee",
}

Data.PRESET_FIELDS = {
    "show_mission", "show_chapter", "show_progress", "show_location", "show_precise_location",
    "show_character", "show_character_icon", "icon_option", "show_runner_logo",
    "show_activity", "show_vehicle", "show_menu_state", "show_button_1", "show_button_2",
    "button_2_use_runner", "show_wanted", "show_radio", "radio_listening_mode",
    "radio_station_icon", "show_song_cover_art", "show_song_button", "song_button_service",
    "show_clock", "use_12h_clock", "show_weather", "show_money", "show_speed",
    "show_fps", "show_elapsed", "use_mph",
}

Data.PHONE_NAV_PAD_HASHES = {
    up = { 0x911CB09E, 0x0DC15ADD, 0x6319DB71 },
    down = { 0x4403F97F, 0xB1DA5574, 0x05CA7C52 },
    left = { 0xAD7FCC5B, 0x1AF81D9E, 0xA65EBAB4 },
    right = { 0x65F9EC5B, 0x82A9B758, 0xDEB34313 },
    accept = { 0x43DBF61F, 0x37933367, 0xC7B5340A },
    back = { 0x308588E6, 0x22A3B800, 0x156F7119 },
}

Data.PHONE_NAV_KEYS = {
    up = { "UP" }, down = { "DOWN" }, left = { "LEFT" }, right = { "RIGHT" },
    accept = { "ENTER", "RETURN" }, back = { "BACKSPACE", "BACK", "ESCAPE" },
}

Data.PHONE_NAV_PADS = {
    up = { "DPAD_UP" }, down = { "DPAD_DOWN" }, left = { "DPAD_LEFT" }, right = { "DPAD_RIGHT" },
    accept = { "A", "CROSS" }, back = { "B", "CIRCLE" },
}

Data.PHONE_HAPTICS = {
    nav = { 20, 32 }, select = { 28, 48 }, toggle_on = { 28, 48 },
    toggle_off = { 24, 38 }, back = { 24, 42 }, locked = { 45, 72 },
}

Data.PHONE_SFX_CUE = {
    nav = "nav", select = "select", toggle_on = "select",
    toggle_off = "toggle_off", back = "back", locked = "back",
}

Data.PHONE_RT_PAGE_TITLES = {
    story = "Story & Character", world = "World & Driving", radio = "Radio & Music",
    icons = "Icons & Links", custom_img = "Custom Images", extra = "Clock, Cash & Speed",
    app = "System", phone = "Phone Settings", report = "Report Issue",
}

Data.PRT_UI = {
    char_labels = { "Jason", "Lucia", "Together" },
    dim_28 = { 255, 255, 255, 0.28 }, dim_32 = { 255, 255, 255, 0.32 },
    dim_34 = { 255, 255, 255, 0.34 }, dim_48 = { 255, 255, 255, 0.48 },
    light_dim_48 = { 28, 32, 42, 0.48 }, photo_scrim = { 10, 10, 18, 0.24 },
    region_slots = { 8, 9, 10, 11, 12, 13 },
    region_labels = { "Vice", "Keys", "Grass", "Port", "Ambr.", "Kalaga" },
    icon_slots = { 0, 1, 2, 3, 8 },
    icon_labels = { "Full", "VI", "Cover", "Mono", "Cards" },
    runner_slots = { 14, 15, 16, 17 },
    runner_labels = { "Larp", "VODKA", "ReVIve", "PengVIn" },
    radio_slots = { 38, 34, 29, 28, 41, 32 },
    theme_labels = { "Rain", "Dark", "Light", "Sunset", "Discord", "Custom" },
    rain_thumb_uv = { 0.15, 0.12, 0.85, 0.52 },
    wp_thumb_uv = { 0.12, 0.10, 0.88, 0.55 },
}

Data.PREVIEW_RADIO_SLOT = {
    ["afrobank fm"] = 21, ["back country radio"] = 22, ["the chamber 106.6"] = 23,
    ["circoloco records radio"] = 24, ["cocoteo fm"] = 25, ["dirty south classics"] = 26,
    ["emotion 98.3"] = 27, ["flash fm"] = 28, ["gloriana blues radio"] = 29,
    ["honey fm"] = 30, ["kaleidoscope fm"] = 31, ["radio la ola"] = 32,
    ["leonida jazz radio"] = 33, ["thrillbilly mud club radio"] = 34, ["radio on-u"] = 35,
    ["stockyard fm"] = 36, ["symphony fm"] = 37, ["the vault"] = 38,
    ["the wipe"] = 39, ["vcrr"] = 40, ["vice city fm"] = 41,
    ["v-rock"] = 42, ["wktt"] = 43, ["worldwide fm"] = 44,
    ["media player"] = 45, ["the sniper of la perle"] = 45,
}

Data.PREVIEW_CHAR_SLOTS = {
    { 4, 5, 6 }, { 48, 49, 50 }, { 51, 52, 53 }, { 54, 55, 56 }, { 57, 58, 59 },
}

local function format_clock(h: number, m: number, use_12h: boolean): string
    local hh = math.floor(h) % 24
    local mm = math.floor(m) % 60
    if use_12h then
        local ampm = if hh < 12 then "AM" else "PM"
        local h12 = hh % 12
        if h12 == 0 then
            h12 = 12
        end
        return string.format("%d:%02d %s", h12, mm, ampm)
    end
    return string.format("%02d:%02d", hh, mm)
end

Data.format_clock = format_clock

local FICTIONAL_GTA_MAKES: { [string]: boolean } = {
    albany = true, annis = true, benefactor = true, bf = true, bollokan = true, bravado = true,
    brute = true, buckingham = true, canis = true, chariot = true, cheval = true, classique = true,
    coil = true, declasse = true, dewbauchee = true, dinka = true, dundreary = true, emperor = true,
    enus = true, fathom = true, gallivanter = true, grotti = true, hijak = true, hvy = true,
    imponte = true, invetero = true, jobuilt = true, karin = true, kraken = true, lampadati = true,
    lcc = true, maibatsu = true, mammoth = true, maxwell = true, mtl = true, nagasaki = true,
    obey = true, ocelot = true, overflod = true, pegassi = true, penaud = true, pfister = true,
    principe = true, progen = true, rune = true, schyster = true, shitzu = true, speedophile = true,
    stanley = true, truffade = true, ubermacht = true, vapid = true, vulcar = true, vysser = true,
    weeny = true, western = true, willard = true, zirconium = true,
}

function Data.format_preview(cfg: { [string]: any }, v: { [string]: any }): (string, string)
    if not cfg.enabled then
        return "(RPC Paused)", "Turn on Discord RPC above"
    end

    local eff_character = cfg.show_character or (v.demo_show_character == true)
    local eff_clock = cfg.show_clock or (v.demo_show_clock == true)
    local eff_weather = cfg.show_weather or (v.demo_show_weather == true)
    local eff_speed = cfg.show_speed or (v.demo_show_speed == true)
    local eff_radio = cfg.show_radio or (v.demo_show_radio == true)
    local eff_listening = cfg.radio_listening_mode or (v.demo_listening_mode == true)

    local loc_prep = "in "
    local loc_name = v.region
    if cfg.show_location and cfg.show_precise_location and type(Data.lookup_place) == "function"
        and type(v.x) == "number" and type(v.y) == "number" and type(v.z) == "number" then
        local place = Data.lookup_place(v.x, v.y, v.z)
        if type(place) == "string" and place ~= "" then
            loc_name = place
            loc_prep = "at "
        end
    end
    local function with_loc(prefix: string): string
        if cfg.show_location and loc_name ~= "" then
            return prefix .. " " .. loc_prep .. loc_name
        end
        return prefix
    end
    local veh_name: string? = nil
    local veh_verb: string? = nil
    if cfg.show_vehicle and v.in_vehicle then
        if type(v.vehicle_addon_name) == "string" and v.vehicle_addon_name ~= "" then
            veh_name = v.vehicle_addon_name
        elseif type(Data.lookup_vehicle) == "function" and type(v.vehicle_model) == "string" and v.vehicle_model ~= "" then
            veh_name, veh_verb = Data.lookup_vehicle(v.vehicle_model)
        end
        if cfg.real_car_names ~= 3 and type(v.vehicle_game_name) == "string" and v.vehicle_game_name ~= "" then
            local gm = if type(v.vehicle_game_make) == "string" then v.vehicle_game_make else ""
            local gm_low = string.lower(gm)
            local is_real_make = gm_low ~= "" and gm_low ~= "null" and gm_low ~= "none" and gm_low ~= "-" and not FICTIONAL_GTA_MAKES[gm_low]
            if veh_name == nil or is_real_make then
                if is_real_make and string.find(string.lower(v.vehicle_game_name), gm_low, 1, true) == nil then
                    local yr, rest = string.match(v.vehicle_game_name, "^('%d%d)%s+(.+)$")
                    if yr ~= nil and rest ~= nil then
                        veh_name = yr .. " " .. gm .. " " .. rest
                    else
                        veh_name = gm .. " " .. v.vehicle_game_name
                    end
                else
                    veh_name = v.vehicle_game_name
                end
            end
        end
    end
    local function veh_article(name: string): string
        local c = string.lower(string.sub(name, 1, 1))
        return if c == "a" or c == "e" or c == "i" or c == "o" or c == "u" then ("an " .. name) else ("a " .. name)
    end

    local line1 = "Exploring Leonida"
    local is_menu_override = false
    if cfg.show_menu_state and (not v.online or v.initial_loading) then
        line1 = "Main Menu / Loading"
        is_menu_override = true
    elseif cfg.show_menu_state and v.loading then
        line1 = "Loading Screen"
        is_menu_override = true
    elseif cfg.show_menu_state and v.paused then
        line1 = "In Menu"
        is_menu_override = true
    elseif cfg.show_activity and v.switching_char then
        line1 = "Switching Characters"
        is_menu_override = true
    elseif cfg.show_activity and v.in_cutscene then
        line1 = "In a Cutscene"
    elseif eff_listening and v.online and not v.paused and not v.loading and not v.initial_loading and not v.wasted and not v.busted and v.mod_song ~= "" then
        return v.mod_song, (if v.mod_artist ~= "" then v.mod_artist elseif v.mod_station ~= "" then v.mod_station else "Custom Radio")
    elseif eff_listening and v.online and not v.paused and not v.loading and not v.initial_loading and not v.wasted and not v.busted and v.radio_is_custom == true and type(v.radio_song_title) == "string" and v.radio_song_title ~= "" then
        local c_art = if type(v.radio_song_artist) == "string" then v.radio_song_artist else ""
        return v.radio_song_title, (if c_art ~= "" then c_art elseif v.radio_station ~= "" then v.radio_station else "Custom Radio")
    elseif eff_listening and v.online and not v.paused and not v.loading and not v.initial_loading and not v.wasted and not v.busted and v.radio_station ~= "" and (v.radio_track_hash ~= 0 or v.radio_song_text_hash ~= 0) then
        return "Listening to Radio Song", v.radio_station .. " (live track on Discord)"
    elseif cfg.show_activity and v.mod_details ~= "" then
        line1 = v.mod_details
    elseif cfg.show_activity and v.wasted then
        line1 = with_loc("Wasted")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.busted then
        line1 = with_loc("Busted")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.minigame ~= "" then
        line1 = v.minigame
    elseif cfg.show_activity and v.in_shootout then
        line1 = with_loc("In a Shootout")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.in_melee then
        line1 = with_loc("In a Fight")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.on_call then
        line1 = with_loc("On a Phone Call")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.phone_ringing then
        line1 = with_loc("Incoming Call")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.phone_open then
        local p_lbl = if v.phone_app ~= "" then ("Using " .. v.phone_app) else "On the Phone"
        line1 = with_loc(p_lbl)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.mod_activity ~= "" then
        line1 = with_loc(v.mod_activity)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.in_race then
        local r_base = if veh_name ~= nil then ("Racing " .. veh_article(veh_name)) else "Racing"
        line1 = with_loc(r_base)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.in_mod_shop == true then
        local m_base = if veh_name ~= nil then ("Customizing " .. veh_article(veh_name)) else "Customizing a Vehicle"
        line1 = with_loc(m_base)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    else
        if cfg.show_mission and v.in_mission then
            line1 = with_loc("On a Mission")
        elseif cfg.show_activity then
            if v.in_vehicle and veh_name ~= nil then
                local vbase: string
                if v.is_passenger == true then
                    vbase = "Riding in " .. veh_article(veh_name)
                elseif v.activity == "Flying" or veh_verb == "Flying" then
                    vbase = "Flying " .. veh_article(veh_name)
                elseif v.activity == "Boating" or veh_verb == "Boating" then
                    vbase = "Boating in " .. veh_article(veh_name)
                elseif veh_verb == "Riding" then
                    vbase = "Riding " .. veh_article(veh_name)
                else
                    vbase = "Driving " .. veh_article(veh_name)
                end
                if cfg.show_location and v.region ~= "" then
                    local vp = if v.activity == "Flying" or veh_verb == "Flying" then " over " else " in "
                    line1 = vbase .. vp .. v.region
                else
                    line1 = vbase
                end
            elseif cfg.show_location and loc_name ~= "" then
                if v.activity == "Flying" then
                    line1 = "Flying over " .. v.region
                elseif v.activity == "Skydiving" then
                    line1 = "Skydiving over " .. v.region
                elseif v.activity == "Parachuting" then
                    line1 = "Parachuting over " .. v.region
                elseif v.activity == "Boating" then
                    line1 = "Boating in " .. v.region
                elseif v.activity == "Diving" then
                    line1 = if v.region == "Leonida" then "Diving in the Ocean" else ("Diving in " .. v.region)
                elseif v.activity == "Swimming" then
                    line1 = if v.region == "Leonida" then "Swimming in the Ocean" else ("Swimming in " .. v.region)
                elseif v.activity == "Driving" then
                    line1 = "Driving in " .. v.region
                elseif loc_prep == "at " then
                    line1 = "Hanging Out at " .. loc_name
                else
                    line1 = "Exploring " .. loc_name
                end
            else
                line1 = if v.activity == "On Foot" then "Exploring Leonida" else v.activity
            end
        elseif cfg.show_location and loc_name ~= "" then
            line1 = (if loc_prep == "at " then "At " else "In ") .. loc_name
        end
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    end
    if not is_menu_override and not v.wasted and not v.busted and eff_speed and cfg.show_activity and v.in_vehicle then
        local spd = if cfg.use_mph then (tostring(v.speed_mph) .. " MPH") else (tostring(v.speed_kph) .. " KM/H")
        line1 = line1 .. " (" .. spd .. ")"
    end

    local bot_parts: { string } = {}
    if not is_menu_override and cfg.show_activity and v.mod_state ~= "" then
        table.insert(bot_parts, v.mod_state)
    end
    local money_str = ""
    if v.online and not v.initial_loading and not v.loading and cfg.show_money and type(v.money) == "number" and v.money >= 0 then
        local digits = tostring(math.floor(v.money))
        local with_commas = string.reverse((string.gsub(string.reverse(digits), "(%d%d%d)", "%1,")))
        if string.sub(with_commas, 1, 1) == "," then
            with_commas = string.sub(with_commas, 2)
        end
        money_str = "$" .. with_commas
    end
    local m_txt = if cfg.show_mission then (if v.in_mission and v.active_mission ~= "" then v.active_mission elseif v.last_mission ~= "" then v.last_mission else "") else ""
    if cfg.show_chapter and v.story_chapter >= 1 and v.story_chapter <= 5 then
        local ch_prefix = if (#bot_parts > 0 or m_txt ~= "" or money_str ~= "") then "Ch. " else "Chapter "
        table.insert(bot_parts, ch_prefix .. tostring(v.story_chapter))
    end
    if m_txt ~= "" then
        table.insert(bot_parts, m_txt)
    end
    if not is_menu_override and cfg.show_wanted and v.wanted_level > 0 then
        table.insert(bot_parts, string.rep("*", math.min(5, v.wanted_level)) .. " Wanted")
    end
    if not is_menu_override and not v.wasted and not v.busted and eff_radio and v.radio_station ~= "" then
        table.insert(bot_parts, "Radio: " .. v.radio_station)
    end
    if eff_clock then
        table.insert(bot_parts, format_clock(v.clock_h, v.clock_m, cfg.use_12h_clock))
    end
    if not is_menu_override and eff_weather and v.weather_hash ~= 0 then
        table.insert(bot_parts, "Weather")
    end
    if cfg.show_fps and type(v.fps) == "number" and v.fps > 0 then
        table.insert(bot_parts, tostring(math.floor(v.fps)) .. " FPS")
    end
    if money_str ~= "" then
        local cand_l2 = if #bot_parts > 0 then (table.concat(bot_parts, " | ") .. " | " .. money_str) else money_str
        local cand_l1 = line1 .. " | " .. money_str
        if #cand_l2 > 34 and #cand_l1 <= 33 then
            line1 = cand_l1
        else
            table.insert(bot_parts, money_str)
        end
    end
    local line2 = if #bot_parts > 0 then table.concat(bot_parts, " | ") else "Story Progress"
    return line1, line2
end

Data.MENU_TOGGLES = {
    core = {
        { "show_mission", "Show Mission / Free Roam", "Show live active mission title (via VISE Story Flow) and latest story mission." },
        { "show_chapter", "Show Story Chapter", "Show current GTA VI story chapter (Chapter 1-5) live from VISE Story Flow (spoiler-free)." },
        { "show_progress", "Show Story Progress %", "Show story completion percentage from save header." },
        { "show_location", "Show World Location", "Show current Leonida region (Vice City, Vice Keys, etc.)." },
        { "show_precise_location", "Precise Location (Houses & Shops)", "Show exact safehouses, shops, and landmarks when nearby (e.g. Jason's House)." },
        { "show_character", "Show Character Text", "Show whether you are playing as Jason or Lucia in text." },
        { "show_character_icon", "Character Small Icon (Jason/Lucia)", "Show Jason or Lucia in the Discord RPC small image badge." },
        { "show_activity", "Show Activity", "Show On Foot / Driving / Flying / Minigames state." },
        { "show_vehicle", "Show Vehicle Name", "Show the exact vehicle you are driving, riding, flying, or boating (e.g. Driving a Banshee)." },
    },
    buttons = {
        { "solo_character_icon", "Solo Portrait Only", "Always show your active character's portrait instead of the Jason & Lucia Together badge." },
        { "show_runner_logo", "Use Runner Logo as Big Icon (If Available)", "Show the detected runner's logo as the main Discord image when available; otherwise uses your GTA VI icon." },
        { "show_button_1", "Show Button 1 (Mod Link)", "Show the first clickable profile button on your Discord card." },
        { "show_button_2", "Show Button 2 (Custom / VISE)", "Show the second clickable profile button (customize text & link in Web Dashboard)." },
        { "button_2_use_runner", "Button 2: Link to Runner", "Use your detected runner link when available (off = Custom Button 2 / VISE)." },
    },
    radio = {
        { "show_wanted", "Show Wanted Stars", "Show active wanted level stars when pursued by police." },
        { "show_radio", "Show Radio Station", "Show the currently playing Leonida radio station when tuned in." },
        { "radio_listening_mode", "Listening To Radio Song", "Switch Discord status to 'Listening to <Song>' with a progress bar when music plays on the radio." },
        { "radio_station_icon", "Radio Station as Big Icon", "Show the active radio station logo as the big Discord image while listening." },
        { "show_song_cover_art", "Song Cover Art as Big Icon", "Look up and display the playing radio song's album cover art on Discord (default off)." },
        { "show_song_button", "Show Song Link Button (Radio)", "Show a clickable search button on Discord while a radio song is playing (default off)." },
    },
    extras = {
        { "show_elapsed", "Show Elapsed Timer", "Show live session elapsed time on Discord." },
        { "show_clock", "Show In-Game Clock", "Show current Leonida in-game time." },
        { "use_12h_clock", "Clock Format: 12h (off = 24h)", "Switch displayed in-game clock between 12-hour (6:45 PM) and 24-hour (18:45)." },
        { "show_weather", "Show Leonida Weather", "Show current in-game weather (e.g. Clear Skies, Rain, Thunderstorm)." },
        { "show_money", "Show Cash / Money", "Show your current cash balance (wallet + bank) on Discord (default off)." },
        { "show_speed", "Show Vehicle Speed", "Show live speed while in a vehicle." },
        { "use_mph", "Speed Units: MPH (off = KM/H)", "Switch displayed vehicle speed between MPH and KM/H." },
        { "show_fps", "Show Live FPS", "Show smoothed GTA VI frame rate on Discord (default off, zero native calls)." },
    },
}

Data.CARRIED_SPORT_MODELS = {
    { "prop_am_basketball_01a", "Playing Basketball" },
    { "w_sports_basketball_01", "Playing Basketball" },
    { "w_sports_fishingrod_01", "Fishing" },
    { "w_me_golf_driver_01", "Playing Golf" },
    { "prop_am_tennis_racket_01a", "Playing Tennis" },
    { "prop_am_volleyball_01a", "Playing Volleyball" },
    { "w_sports_football_02", "Playing Football" },
    { "prop_am_flying_disc_01a", "Playing Frisbee" },
    { "prop_am_tv_remote_01a", "Watching TV" },
}

Data.PRT_TOGGLE_ROWS = {
    story = {
        { "Mission Name", "show_mission", false, "Live active mission via VISE Story Flow" },
        { "Story Chapter", "show_chapter", false, "Shows Chapter 1-5 on your Discord card" },
        { "Progress %", "show_progress", false, "Story completion percentage from save" },
        { "Character Text", "show_character", false, "Show Jason or Lucia name in status line" },
        { "Portrait Badge", "show_character_icon", false, "Small corner portrait of active character", "portrait_badge" },
        { "Menu / Loading", "show_menu_state", false, "Show In Menu & Loading Screen states" },
    },
    extra = {
        { "In-Game Clock", "show_clock", false, "Show current Leonida time of day" },
        { "12-Hour Clock", "use_12h_clock", false, "Use AM/PM format instead of 24-hour" },
        { "Cash Balance", "show_money", false, "Show active character wallet cash" },
        { "Vehicle Speed", "show_speed", false, "Show live driving speed on Discord" },
        { "Use MPH", "use_mph", false, "Display speed in MPH instead of KM/H" },
        { "Live FPS", "show_fps", false, "Show smoothed GTA VI frame rate on Discord (zero overhead)" },
        { "Elapsed Timer", "show_elapsed", false, "Show total session play timer" },
    },
    world_top = {
        { "Leonida Region", "show_location", false, "Show current neighborhood or waterway" },
        { "Precise Places", "show_precise_location", false, "Nearby safehouses, shops, gyms & spots" },
        { "Activities", "show_activity", false, "Combat, sports, workouts & minigames" },
        { "Vehicle Name", "show_vehicle", false, "Exact car, bike, boat or aircraft model" },
    },
    world_bot = {
        { "Wanted Stars", "show_wanted", false, "Live police wanted level on your card" },
        { "Live Weather", "show_weather", false, "Current Leonida sky & storm conditions" },
    },
    radio = {
        { "Radio Station", "show_radio", false, "Show the Leonida radio station you're listening to" },
        { "Listening Mode", "radio_listening_mode", false, "Show 'Listening to' card with live song progress bar" },
        { "Station Logo", "radio_station_icon", false, "Show the radio station logo as your main Discord icon", "radio_logos" },
        { "Album Cover Art", "show_song_cover_art", false, "Show song album artwork when music plays on the radio" },
        { "Song Link Button", "show_song_button", false, "Add a clickable button on Discord to open the playing song" },
    },
}

Data.PRT_REPORT_ROWS = {
    { "wrong_location", "Wrong / Missing Location", "Send Location Report?", "Report an incorrect or missing Leonida place at your current coords" },
    { "missing_vehicle", "Missing / Wrong Vehicle", "Send Vehicle Report?", "Report an unnamed or mislabeled vehicle hash you are currently in" },
    { "missing_song", "Missing / Wrong Song", "Send Radio Report?", "Report a missing or mismatched radio station or track hash" },
    { "wrong_activity", "Wrong / Stuck Activity", "Send Activity Report?", "Report an incorrect or stuck Discord activity status" },
}

local PREVIEW_SQ_RING_UV = { 324 / 640, 562 / 800, 400 / 640, 638 / 800 }
local PREVIEW_TH_RING_UV = { 408 / 640, 562 / 800, 506 / 640, 638 / 800 }
local PREVIEW_CIRC_RING_UV = { 516 / 640, 562 / 800, 592 / 640, 638 / 800 }

function Data.prt_preview_slots(cfg: { [string]: any }, v: { [string]: any }, demo_icon_override: number?): (number, number?, string)
    local eff_icon = if v.demo == true and demo_icon_override ~= nil then demo_icon_override else cfg.icon_option
    local eff_radio_icon = (cfg.show_radio and cfg.radio_listening_mode and cfg.radio_station_icon) or (v.demo_radio_station_icon == true)
    local eff_runner = cfg.show_runner_logo or (v.demo_show_runner_logo == true)
    local large = 0
    if cfg.use_official_app_id then
        return 7, nil, ""
    end
    local mg = string.lower(tostring(v.minigame or ""))
    if cfg.show_activity and string.find(mg, "tenebrae lux", 1, true) ~= nil then
        large = 18
    elseif cfg.show_activity and string.find(mg, "street trash", 1, true) ~= nil then
        large = 19
    elseif cfg.show_activity and string.find(mg, "time jackers", 1, true) ~= nil then
        large = 20
    elseif eff_radio_icon and type(v.radio_station) == "string" and v.radio_station ~= "" then
        local rs = Data.PREVIEW_RADIO_SLOT[string.lower(v.radio_station)]
        if rs ~= nil then
            large = rs
        end
    end
    if large == 0 then
        if eff_runner then
            large = 14
        elseif eff_icon == 5 then
            local rg = string.lower(tostring(v.region or ""))
            if string.find(rg, "key", 1, true) ~= nil then
                large = 9
            elseif string.find(rg, "grass", 1, true) ~= nil or string.find(rg, "swamp", 1, true) ~= nil then
                large = 10
            elseif string.find(rg, "gellhorn", 1, true) ~= nil or string.find(rg, "port", 1, true) ~= nil then
                large = 11
            elseif string.find(rg, "ambrosia", 1, true) ~= nil then
                large = 12
            elseif string.find(rg, "kalaga", 1, true) ~= nil or string.find(rg, "north", 1, true) ~= nil then
                large = 13
            else
                large = 8
            end
        else
            large = math.clamp(eff_icon, 1, 4) - 1
        end
    end
    local small: number? = nil
    local small_slot = ""
    if cfg.show_character_icon and v.online and not v.initial_loading and not v.loading then
        local cset = Data.PREVIEW_CHAR_SLOTS[math.clamp(cfg.character_icon_style, 1, #Data.PREVIEW_CHAR_SLOTS)] or Data.PREVIEW_CHAR_SLOTS[1]
        if v.together and not cfg.solo_character_icon then
            small = cset[3]
            small_slot = "together"
        elseif v.protagonist == "Jason" then
            small = cset[1]
            small_slot = "jason"
        elseif v.protagonist == "Lucia" then
            small = cset[2]
            small_slot = "lucia"
        end
    end
    return large, small, small_slot
end

function Data.prt_draw_footer_card(D: any, T: { [string]: any }, blur_key: string?, p_key: string?, sw: number, cur_row: any, ctx: any)
    local desc = cur_row.desc or ""
    if desc == "" then
        return
    end
    local cfg = ctx.cfg
    local pv = cur_row.preview
    local title_col = if cur_row.kind == "danger" then T.danger else T.accent
    local prt_text = ctx.text
    local prt_text_wrap = ctx.text_wrap
    local prt_text_center = ctx.text_center
    local prt_draw_card_box = ctx.draw_card_box
    local prt_draw_preview_tile = ctx.draw_preview_tile
    local prt_tex = ctx.tex
    local PRT_UI = Data.PRT_UI
    local PHONE_THEMES = Data.PHONE_THEMES
    local PHONE_THEME_NAMES = Data.PHONE_THEME_NAMES
    local PREVIEW_CHAR_SLOTS = Data.PREVIEW_CHAR_SLOTS

    if pv == "test_presence" and ctx.demo_preset_index > 0 and p_key ~= nil then
        local prev_l1, prev_l2, prev_large, prev_small, prev_listening = ctx.get_preview()
        local box_h = 132
        local box_y = 1030 - box_h
        prt_draw_card_box(D, T, blur_key, p_key, sw, 32, box_y, 554, box_h, 13, T.panel, false)
        prt_text(D, if prev_listening then "Listening" else "Playing", 48, box_y + 12, 15, T.muted, 240, false, false)
        if cur_row.value_text ~= nil and cur_row.value_text ~= "" then
            prt_text(D, cur_row.value_text, 566, box_y + 12, 15, T.coral, 200, true, true)
        end
        prt_draw_preview_tile(D, p_key, prev_large, 48, box_y + 36, 80, T.white)
        if prev_small ~= nil then
            D.shape("circle", 101, box_y + 87, 34, 34, T.panel)
            prt_draw_preview_tile(D, p_key, prev_small, 103, box_y + 89, 30, T.white)
        end
        prt_text(D, "Grand Theft Auto VI", 146, box_y + 36, 19, T.ink, 420, false, true)
        prt_text(D, prev_l1, 146, box_y + 62, 17, T.ink, 420, false, false)
        prt_text(D, prev_l2, 146, box_y + 86, 16, T.muted, 420, false, false)
        return
    end

    local has_strip = (pv == "phone_theme")
        or (p_key ~= nil and (
            pv == "char_portrait"
            or pv == "solo_portrait"
            or pv == "portrait_badge"
            or pv == "gtavi_icon"
            or pv == "runner_logo"
            or pv == "radio_logos"
        ))
    if not has_strip then
        local _, desc_h = prt_text_wrap(D, desc, 54, 0, 20, T.muted, 510, 3, false, true)
        local box_h = math.max(98, math.ceil(54 + desc_h + 16))
        local box_y = 1030 - box_h
        prt_draw_card_box(D, T, blur_key, p_key, sw, 32, box_y, 554, box_h, 13, T.panel, false)
        prt_text(D, cur_row.label, 54, box_y + 20, 20, title_col, 510, false, true)
        prt_text_wrap(D, desc, 54, box_y + 54, 20, T.muted, 510, 3, false, false)
        return
    end

    local strip_h = if pv == "radio_logos" then 78
        elseif pv == "phone_theme" then 96
        elseif pv == "gtavi_icon" or pv == "runner_logo" then 106
        else 114
    local _, desc_h = prt_text_wrap(D, desc, 54, 0, 19, T.muted, 510, 2, false, true)
    local box_h = math.ceil(54 + strip_h + 12 + desc_h + 16)
    local box_y = 1030 - box_h
    prt_draw_card_box(D, T, blur_key, p_key, sw, 32, box_y, 554, box_h, 13, T.panel, false)
    prt_text(D, cur_row.label, 54, box_y + 20, 20, title_col, 340, false, true)
    if cur_row.value_text ~= nil and cur_row.value_text ~= "" then
        prt_text(D, cur_row.value_text, 564, box_y + 20, 18, T.ink, 190, true, true)
    end

    local sy = box_y + 56
    if pv == "char_portrait" or pv == "solo_portrait" or pv == "portrait_badge" then
        local cset = PREVIEW_CHAR_SLOTS[math.clamp(cfg.character_icon_style, 1, #PREVIEW_CHAR_SLOTS)] or PREVIEW_CHAR_SLOTS[1]
        local sz, gap = 84, 56
        local sx = 54 + (510 - (3 * sz + 2 * gap)) / 2
        local p_labels = PRT_UI.char_labels
        local c_slot_names = { "jason", "lucia", "together" }
        local solo_on = cfg.solo_character_icon
        local badge_on = cfg.show_character_icon
        for i = 1, 3 do
            local tx = sx + (i - 1) * (sz + gap)
            local is_dim = (pv == "portrait_badge" and not badge_on) or (i == 3 and solo_on)
            local is_hi = (pv == "solo_portrait") and ((solo_on and i <= 2) or (not solo_on and i == 3))
            if is_hi then
                D.image(prt_tex("preview", p_key :: string, "gta6_discord_rpc_preview"), tx - 6, sy - 6, sz + 12, sz + 12, T.border, PREVIEW_CIRC_RING_UV)
            end
            local ck: string?, ctn = nil, ""
            if cfg.character_icon_style == 6 then
                ck, ctn = ctx.ensure_custom_slot_key(c_slot_names[i], false)
            end
            if ck ~= nil then
                D.image(prt_tex("c_" .. c_slot_names[i], ck, ctn), tx, sy, sz, sz, if is_dim then PRT_UI.dim_28 else T.white)
            else
                prt_draw_preview_tile(D, p_key :: string, cset[i], tx, sy, sz, if is_dim then PRT_UI.dim_28 else T.white)
            end
            local lbl = if i == 3 and solo_on and pv == "solo_portrait" then "Hidden"
                elseif i == 3 and solo_on then "Solo On"
                else p_labels[i]
            prt_text_center(D, lbl, tx + sz / 2, sy + sz + 12, 17, if is_hi then T.ink elseif is_dim then T.muted else T.ink, is_hi)
        end
    elseif pv == "gtavi_icon" then
        if cfg.icon_option == 6 then
            local cl_k, cl_tn = ctx.ensure_custom_slot_key("large", false)
            local sz = 78
            local sx = 54 + (510 - sz) / 2
            D.image(prt_tex("preview", p_key :: string, "gta6_discord_rpc_preview"), sx - 6, sy - 6, sz + 12, sz + 12, T.border, PREVIEW_SQ_RING_UV)
            if cl_k ~= nil then
                D.image(prt_tex("c_large", cl_k, cl_tn), sx, sy, sz, sz, T.white)
                prt_text_center(D, "Custom Art", sx + sz / 2, sy + sz + 12, 17, T.ink, true)
            else
                prt_draw_preview_tile(D, p_key :: string, 0, sx, sy, sz, PRT_UI.dim_48)
                prt_text_center(D, "Not Uploaded", sx + sz / 2, sy + sz + 12, 17, T.muted, false)
            end
        elseif cfg.icon_option == 5 then
            local r_slots = PRT_UI.region_slots
            local r_labels = PRT_UI.region_labels
            local sz, gap = 74, 12
            local sx = 54 + (510 - (6 * sz + 5 * gap)) / 2
            for i = 1, 6 do
                local tx = sx + (i - 1) * (sz + gap)
                prt_draw_preview_tile(D, p_key :: string, r_slots[i], tx, sy, sz, T.white)
                prt_text_center(D, r_labels[i], tx + sz / 2, sy + sz + 12, 16, T.ink, false)
            end
        else
            local i_slots = PRT_UI.icon_slots
            local i_labels = PRT_UI.icon_labels
            local sz, gap = 76, 26
            local sx = 54 + (510 - (5 * sz + 4 * gap)) / 2
            local is_light = (T == PHONE_THEMES[3])
            for i = 1, 5 do
                local tx = sx + (i - 1) * (sz + gap)
                local is_sel = (i == cfg.icon_option)
                if is_sel then
                    D.image(prt_tex("preview", p_key :: string, "gta6_discord_rpc_preview"), tx - 6, sy - 6, sz + 12, sz + 12, T.border, PREVIEW_SQ_RING_UV)
                end
                local tile_tint = if i == 4 and is_light
                    then (if is_sel then T.ink else PRT_UI.light_dim_48)
                    elseif is_sel then T.white
                    else PRT_UI.dim_48
                prt_draw_preview_tile(D, p_key :: string, i_slots[i], tx, sy, sz, tile_tint)
                prt_text_center(D, i_labels[i], tx + sz / 2, sy + sz + 12, 17, if is_sel then T.ink else T.muted, is_sel)
            end
        end
    elseif pv == "runner_logo" then
        local r_slots = PRT_UI.runner_slots
        local r_labels = PRT_UI.runner_labels
        local sz, gap = 76, 38
        local sx = 54 + (510 - (4 * sz + 3 * gap)) / 2
        local on = cfg.show_runner_logo
        local tint = if on then T.white else PRT_UI.dim_34
        local lcol = if on then T.ink else T.muted
        for i = 1, 4 do
            local tx = sx + (i - 1) * (sz + gap)
            prt_draw_preview_tile(D, p_key :: string, r_slots[i], tx, sy, sz, tint)
            prt_text_center(D, r_labels[i], tx + sz / 2, sy + sz + 12, 17, lcol, false)
        end
    elseif pv == "radio_logos" then
        local st_slots = PRT_UI.radio_slots
        local sz, gap = 74, 12
        local sx = 54 + (510 - (6 * sz + 5 * gap)) / 2
        local on = cfg.radio_station_icon
        local tint = if on then T.white else PRT_UI.dim_32
        for i = 1, 6 do
            local tx = sx + (i - 1) * (sz + gap)
            prt_draw_preview_tile(D, p_key :: string, st_slots[i], tx, sy, sz, tint)
        end
    elseif pv == "phone_theme" then
        local cur_theme = math.clamp(math.floor(tonumber(cfg.phone_theme) or 1), 1, #PHONE_THEMES)
        local t_labels = PRT_UI.theme_labels
        local n_th = #PHONE_THEMES
        local tw, th, gap = if n_th >= 6 then 74 else 88, if n_th >= 6 then 58 else 66, if n_th >= 6 then 12 else 15
        local sx = 54 + (510 - (n_th * tw + (n_th - 1) * gap)) / 2
        local rain_thumb, _ = ctx.ensure_rain_bg_keys()
        local wp_thumb, wp_tname = ctx.ensure_custom_wp_keys(false)
        for i = 1, n_th do
            local tx = sx + (i - 1) * (tw + gap)
            local is_sel = (i == cur_theme)
            local th_t = if i == 6 and is_sel then T else PHONE_THEMES[i]
            if is_sel then
                if p_key ~= nil then
                    D.image(prt_tex("preview", p_key, "gta6_discord_rpc_preview"), tx - 6, sy - 6, tw + 12, th + 12, T.border, PREVIEW_TH_RING_UV)
                else
                    D.round_rect(tx - 5, sy - 5, tw + 10, th + 10, 8, T.border)
                end
            end
            if i == 1 and rain_thumb ~= nil then
                D.image(prt_tex("rain", rain_thumb, "gta6_discord_rpc_rain"), tx, sy, tw, th, T.white, PRT_UI.rain_thumb_uv)
            elseif i == 6 and wp_thumb ~= nil then
                D.image(prt_tex("wp", wp_thumb, wp_tname), tx, sy, tw, th, T.white, PRT_UI.wp_thumb_uv)
            else
                D.rect(tx, sy, tw, th, th_t.bg)
                D.rect(tx, sy, tw, 16, th_t.top_fade)
            end
            D.rect(tx + 7, sy + 8, math.floor(tw * 0.42), 4, th_t.accent)
            D.rect(tx + 7, sy + 19, tw - 14, 13, th_t.card_sel)
            D.rect(tx + 7, sy + 36, tw - 14, 13, th_t.card)
            prt_text_center(D, t_labels[i] or PHONE_THEME_NAMES[i], tx + tw / 2, sy + th + 12, 15, if is_sel then T.ink else T.muted, is_sel)
        end
    end

    prt_text_wrap(D, desc, 54, sy + strip_h + 12, 19, T.muted, 510, 2, false, false)
end

function Data.resolve_region(x: number, y: number, z: number): (string, string)
    if y < -7350.0 or (x > -3900.0 and y < -6950.0) then
        return "Leonida Straits", "Leonida Straits"
    end
    local anchors = Data.REGION_ANCHORS
    local best_dist = math.huge
    local best_anchor: any = nil
    for i = 1, #anchors do
        local a = anchors[i]
        local dx = x - a.x
        local dy = y - a.y
        local dist = math.sqrt(dx * dx + dy * dy)
        if dist <= a.radius and dist < best_dist then
            best_dist = dist
            best_anchor = a
        end
    end
    if best_anchor ~= nil then
        return best_anchor.region, best_anchor.name
    end
    if y < -6900.0 then
        return "Leonida Straits", "Leonida Straits"
    elseif y < -4600.0 then
        return "Vice Keys", "Vice Keys"
    elseif y > 4200.0 then
        return "Northern Leonida", "Northern Leonida"
    elseif x < -4200.0 and y > 1200.0 then
        return "Port Gellhorn", "Port Gellhorn"
    elseif x < -3500.0 and y <= 1200.0 then
        return "Grassrivers", "Grassrivers"
    elseif x > -1800.0 and y > -2400.0 and y < 2200.0 then
        return "Vice City", "Vice City"
    elseif z > 220.0 then
        return "Skies of Leonida", "Skies of Leonida"
    end
    return "Leonida", "Leonida"
end

function Data.build_demo_view(d: any, active: boolean): { [string]: any }
    return {
        active = active, demo = true, online = true,
        protagonist = d.protagonist, together = d.together,
        together_in_vehicle = d.together and d.in_vehicle,
        in_mission = d.in_mission, active_mission = "", last_mission = "",
        story_chapter = 0, save_write_count = "",
        in_vehicle = d.in_vehicle, is_passenger = false, in_cutscene = false,
        vehicle_model = d.vehicle_model or "", vehicle_addon_name = "",
        vehicle_addon_maker = "", vehicle_addon_category = "",
        vehicle_game_name = "", vehicle_game_make = "",
        paused = d.paused, loading = d.loading, initial_loading = false,
        phone_open = d.phone_open == true, on_call = d.on_call == true,
        phone_ringing = false, phone_app = "", switching_char = false,
        wasted = d.wasted == true, busted = d.busted == true,
        in_shootout = d.in_shootout == true, in_melee = false, in_race = false,
        in_mod_shop = d.in_mod_shop == true, minigame = d.minigame or "",
        mod_source = "", mod_details = "", mod_state = "", mod_activity = "",
        mod_song = "", mod_artist = "", mod_station = "",
        mod_song_elapsed = 0.0, mod_song_duration = 0.0, mod_song_url = "",
        weather_hash = d.weather_hash or 0, weather_next_hash = 0,
        weather_blend = -1.0, rain_level = -1.0,
        radio_station = d.radio_station or "", radio_is_custom = false,
        radio_hash = 0, radio_track_hash = d.radio_track_hash or 0,
        radio_song_text_hash = 0, radio_song_title = "", radio_song_artist = "",
        radio_track_time = d.radio_track_time or 0.0,
        radio_track_duration = d.radio_track_duration or 0.0,
        demo_show_runner_logo = d.show_runner_logo == true,
        demo_show_button_2 = d.show_button_2 == true,
        demo_show_character = d.show_character == true,
        demo_show_progress = d.show_progress == true,
        demo_show_clock = d.show_clock == true,
        demo_show_weather = d.show_weather == true,
        demo_show_speed = d.show_speed == true,
        demo_show_radio = d.show_radio == true,
        demo_listening_mode = d.listening_mode == true,
        activity = d.activity, region = d.region, landmark = d.region,
        interior_id = 0, x = d.x, y = d.y, z = d.z,
        wanted_level = d.wanted_level, money = -1,
        clock_h = d.clock_h or 18, clock_m = d.clock_m or 45,
        speed_mph = d.speed_mph, speed_kph = d.speed_kph, fps = 60,
    }
end

local PREVIEW_CARD_UV = { 43 / 640, 644 / 800, 597 / 640, 712 / 800 }
local PREVIEW_RING_UV = { 37 / 640, 716 / 800, 603 / 640, 796 / 800 }

local function prt_format_elapsed_data(secs: number): string
    local s = math.max(0, math.floor(secs))
    local h = math.floor(s / 3600)
    local m = math.floor((s % 3600) / 60)
    local r = s % 60
    if h > 0 then
        return string.format("%d:%02d:%02d", h, m, r)
    end
    return string.format("%02d:%02d", m, r)
end

function Data.prt_draw_row(D: any, T: { [string]: any }, blur_key: string?, p_key: string?, sw: number, r: any, y: number, row_h: number, is_sel: boolean, locked: boolean, ctx: any)
    local is_locked_row = locked and r.unlocked ~= true
    local is_danger = r.kind == "danger"
    local cx, cw, rad = 32, 554, 12
    local fill = if is_danger and not is_locked_row
        then (if is_sel then T.card_danger_sel else T.card_danger)
        else (if is_sel then T.card_sel else T.card)

    if is_sel then
        local border = if is_danger and not is_locked_row then T.danger else T.border
        if p_key ~= nil then
            D.image(ctx.tex("preview", p_key, "gta6_discord_rpc_preview"), cx - 6, y - 6, cw + 12, row_h + 12, border, PREVIEW_RING_UV)
        else
            D.round_rect(cx - 6, y - 6, cw + 12, row_h + 12, rad + 6, border)
            D.round_rect(cx - 3.5, y - 3.5, cw + 7, row_h + 7, rad + 3.5, T.gap)
        end
    end
    ctx.draw_card_box(D, T, blur_key, p_key, sw, cx, y, cw, row_h, rad, fill, true)

    local mid_y = y + row_h / 2
    local label_col = if is_locked_row then T.muted elseif is_danger then T.danger else T.ink
    local label_max_w = if r.kind == "choice" then 265 else 365
    ctx.text_mid(D, r.label, cx + 22, mid_y, 24, label_col, label_max_w, false, true)

    local right_x = cx + cw - 22
    if is_locked_row then
        D.shape("lock", right_x - 20, mid_y - 10, 20, 20, T.muted)
        right_x -= 30
    end

    if r.kind == "toggle" then
        ctx.pill_switch(D, T, right_x, mid_y, r.toggle_val == true, is_locked_row)
    elseif r.kind == "choice" then
        local arrow_col = if is_locked_row then T.muted elseif is_sel then T.border else T.accent
        local val_col = if is_locked_row then T.muted else T.ink
        local val_txt = r.value_text or ""
        D.shape("chevron_right", right_x - 18, mid_y - 9, 18, 18, arrow_col)
        local tw = D.measure(val_txt, 22, "plain")
        local tx = right_x - 24
        ctx.text_mid(D, val_txt, tx, mid_y, 22, val_col, 205, true, is_sel)
        D.shape("chevron_left", tx - math.min(tw, 205) - 24, mid_y - 9, 18, 18, arrow_col)
    elseif r.kind == "sub" then
        local chev_col = if is_sel then T.ink else T.muted
        D.shape("chevron_right", right_x - 18, mid_y - 9, 18, 18, chev_col)
        if r.value_text ~= nil and r.value_text ~= "" then
            ctx.text_mid(D, r.value_text, right_x - 26, mid_y, 21, if is_sel then T.ink else T.muted, 150, true, is_sel)
        end
    elseif r.value_text ~= nil and r.value_text ~= "" then
        local val_col = if is_locked_row then T.muted elseif is_danger then T.danger else T.accent
        ctx.text_mid(D, r.value_text, right_x, mid_y, 21, val_col, 150, true, true)
    end
end

function Data.prt_draw_page(D: any, dt: number, ctx: any)
    local w = D.width()
    local cfg = ctx.cfg
    local T = ctx.active_theme()
    local blur_key: string? = nil
    if T.kind == "rain" then
        local rain_key, b_key = ctx.ensure_rain_bg_keys()
        blur_key = b_key
        ctx.set_blur_tname("gta6_discord_rpc_rain_blur")
        if rain_key ~= nil then
            D.image(ctx.tex("rain", rain_key, "gta6_discord_rpc_rain"), 0, 0, w, 1080, T.white)
        else
            D.rect(0, 0, w, 1080, T.bg)
            D.shape("fade_down", 0, 0, w, 160, T.top_fade)
        end
    elseif T.kind == "photo" then
        local wp_key, wp_tname = ctx.ensure_custom_wp_keys(false)
        if wp_key ~= nil then
            blur_key = nil
            D.image(ctx.tex("wp", wp_key, wp_tname), 0, 0, w, 1080, T.white)
            D.rect(0, 0, w, 1080, Data.PRT_UI.photo_scrim)
            D.shape("fade_down", 0, 0, w, 180, T.top_fade)
        else
            local rain_key, b_key = ctx.ensure_rain_bg_keys()
            blur_key = b_key
            ctx.set_blur_tname("gta6_discord_rpc_rain_blur")
            if rain_key ~= nil then
                D.image(ctx.tex("rain", rain_key, "gta6_discord_rpc_rain"), 0, 0, w, 1080, T.white)
            else
                D.rect(0, 0, w, 1080, T.bg)
            end
            D.shape("fade_down", 0, 0, w, 175, T.top_fade)
        end
    elseif T.kind == "backdrop" then
        D.backdrop(0, 0, w, 1080)
        D.rect(0, 0, w, 1080, T.bg)
        D.shape("fade_down", 0, 0, w, 175, T.top_fade)
    else
        D.rect(0, 0, w, 1080, T.bg)
        D.shape("fade_down", 0, 0, w, 160, T.top_fade)
    end

    local logo_key, logo_tname = ctx.ensure_rpc_logo_key()
    local p_key = ctx.ensure_preview_atlas_key()
    local mode = ctx.mode
    local sub_txt = ctx.page_subtitle(mode)
    if mode == "home" then
        ctx.text(D, "Discord RPC", 32, 30, 34, T.ink, 445, false, true)
        local st_label = if not cfg.enabled then "Paused"
            elseif ctx.demo_preset_index > 0 then ("Test Mode (" .. (Data.DEMO_PRESETS[ctx.demo_preset_index].short or "Demo") .. ")")
            else ("Live (" .. ctx.active_preset_label() .. ")")
        local st_col = if not cfg.enabled then T.muted elseif ctx.demo_preset_index > 0 then T.coral else T.green
        D.shape("circle", 34, 75, 10, 10, st_col)
        ctx.text(D, st_label, 52, 70, 21, st_col, 430, false, false)
        if logo_key ~= nil then
            D.image(ctx.tex("logo", logo_key, logo_tname), 518, 24, 68, 68, T.white)
        end
    else
        D.shape("chevron_left", 24, 35, 24, 24, T.accent)
        ctx.text(D, Data.PHONE_RT_PAGE_TITLES[mode] or "Settings", 56, 30, 32, T.ink, 445, false, true)
        local sub_col = if ctx.active_preset ~= "default" and mode ~= "app" and mode ~= "phone" and mode ~= "report" then T.coral else T.muted
        ctx.text(D, sub_txt, 56, 70, 20, sub_col, 445, false, false)
        if logo_key ~= nil then
            D.image(ctx.tex("logo", logo_key, logo_tname), 528, 28, 58, 58, T.white)
        end
    end
    D.rect(32, 104, 554, 1, T.sw_off)

    local rows = ctx.get_rows(mode)
    local count = #rows
    local sel_row = ctx.row
    if count > 0 then
        sel_row = math.clamp(sel_row, 1, count)
        ctx.set_row(sel_row)
    end
    local locked = ctx.active_preset ~= "default"

    if mode == "home" then
        local prev_l1, prev_l2, prev_large, prev_small, prev_listening, prev_small_slot = ctx.get_preview()
        local card_btns: { string } = {}
        if cfg.enabled then
            if cfg.show_button_1 then
                table.insert(card_btns, "Get GTA VI RPC Mod")
            end
            if prev_listening and cfg.show_song_button then
                table.insert(card_btns, "Listen on " .. (ctx.song_service_labels[cfg.song_button_service] or "Spotify"))
            elseif cfg.show_button_2 then
                table.insert(card_btns, if cfg.button_2_use_runner then "Runner Link" else "VISE Script Extender")
            end
        end
        local btn_extra = if #card_btns > 0 then (6 + #card_btns * 40) else 0
        local card_h = 132 + btn_extra
        local max_sy = 84.0 + btn_extra
        local sel_bot = if sel_row <= 3
            then (292 + btn_extra + (sel_row - 1) * 78 + 72)
            else (562 + btn_extra + (sel_row - 4) * 78 + 72)
        local target_sy = math.clamp(sel_bot - 980.0, 0.0, max_sy)
        local lerp_k = math.min(1.0, math.max(0.0, dt) * 16.0)
        local scroll = ctx.home_scroll + (target_sy - ctx.home_scroll) * lerp_k
        if math.abs(target_sy - scroll) < 0.5 then
            scroll = target_sy
        end
        ctx.set_home_scroll(scroll)
        local sy = math.floor(scroll + 0.5)
        D.clip({ 0, 106, w, 932 })

        if 116 + card_h - sy > 106 then
            ctx.draw_card_box(D, T, blur_key, p_key, w, 32, 116 - sy, 554, card_h, 13, T.panel, false)
            local card_hdr = if not cfg.enabled then "Paused"
                elseif prev_listening then "Listening to Grand Theft Auto VI"
                elseif ctx.demo_preset_index > 0 then "Playing (Test Mode)"
                else "Playing"
            ctx.text(D, card_hdr, 48, 128 - sy, 15, if ctx.demo_preset_index > 0 then T.coral else T.muted, 460, false, false)
            D.shape("circle", 544, 134 - sy, 4, 4, T.muted)
            D.shape("circle", 553, 134 - sy, 4, 4, T.muted)
            D.shape("circle", 562, 134 - sy, 4, 4, T.muted)

            local tx, tw = 48, 520
            if p_key ~= nil then
                local cl_k: string?, cl_tn = nil, ""
                if cfg.icon_option == 6 and not cfg.use_official_app_id and not cfg.show_runner_logo and not prev_listening then
                    cl_k, cl_tn = ctx.ensure_custom_slot_key("large", false)
                end
                if cl_k ~= nil then
                    D.image(ctx.tex("c_large", cl_k, cl_tn), 48, 152 - sy, 82, 82, T.white)
                else
                    ctx.draw_preview_tile(D, p_key, prev_large, 48, 152 - sy, 82, T.white)
                end
                if prev_small ~= nil then
                    local cs_k: string?, cs_tn = nil, ""
                    if cfg.character_icon_style == 6 and prev_small_slot ~= "" then
                        cs_k, cs_tn = ctx.ensure_custom_slot_key(prev_small_slot, false)
                    end
                    D.shape("circle", 101, 203 - sy, 34, 34, T.panel)
                    if cs_k ~= nil then
                        D.image(ctx.tex("c_" .. prev_small_slot, cs_k, cs_tn), 103, 205 - sy, 30, 30, T.white)
                    else
                        ctx.draw_preview_tile(D, p_key, prev_small, 103, 205 - sy, 30, T.white)
                    end
                end
                tx, tw = 148, 420
            end
            ctx.text(D, if cfg.enabled then "Grand Theft Auto VI" else "Discord RPC Paused", tx, 151 - sy, 20, if cfg.enabled then T.ink else T.muted, tw, false, true)
            ctx.text(D, prev_l1, tx, 176 - sy, 17, if cfg.enabled then T.ink else T.muted, tw, false, false)
            ctx.text(D, prev_l2, tx, 198 - sy, 16, T.muted, tw, false, false)
            if cfg.enabled and cfg.show_elapsed then
                local el_str = prt_format_elapsed_data(ctx.uptime_s)
                if p_key ~= nil then
                    ctx.draw_preview_tile(D, p_key, 46, tx, 220 - sy, 17, T.green)
                    ctx.text_mid(D, el_str, tx + 23, 229 - sy, 15, T.green, tw - 25, false, true)
                else
                    D.shape("circle", tx, 225 - sy, 8, 8, T.green)
                    ctx.text_mid(D, el_str, tx + 14, 229 - sy, 15, T.green, tw - 18, false, true)
                end
            end
            for bi = 1, #card_btns do
                local by = 248 + (bi - 1) * 40 - sy
                if by + 32 > 106 and by < 1038 then
                    if p_key ~= nil then
                        D.image(ctx.tex("preview", p_key, "gta6_discord_rpc_preview"), 48, by, 522, 32, T.sw_off, PREVIEW_CARD_UV)
                    else
                        D.rect(48, by, 522, 32, T.sw_off)
                    end
                    ctx.text_center(D, card_btns[bi], 309, by + 8, 16, T.ink, true)
                end
            end
        end

        if 290 + btn_extra - sy > 106 then
            ctx.text(D, "QUICK CONTROLS", 34, 264 + btn_extra - sy, 17, T.accent, 360, false, true)
        end
        for i = 1, math.min(3, count) do
            local ry = 292 + btn_extra + (i - 1) * 78 - sy
            if ry + 66 > 106 and ry < 1038 then
                Data.prt_draw_row(D, T, blur_key, p_key, w, rows[i], ry, 66, i == sel_row, locked, ctx)
            end
        end

        if 560 + btn_extra - sy > 106 then
            ctx.text(D, "SETTINGS", 34, 534 + btn_extra - sy, 17, T.accent, 360, false, true)
        end
        for i = 4, count do
            local ry = 562 + btn_extra + (i - 4) * 78 - sy
            if ry + 66 > 106 and ry < 1038 then
                Data.prt_draw_row(D, T, blur_key, p_key, w, rows[i], ry, 66, i == sel_row, locked, ctx)
            end
        end
        D.clip(nil)

        local sb_h = math.floor(900 * (932 / (932 + max_sy)))
        local sb_frac = if max_sy > 0 then math.clamp(sy / max_sy, 0.0, 1.0) else 0.0
        D.rect(600, 120 + math.floor(sb_frac * (900 - sb_h)), 4, sb_h, T.sw_off)
    elseif mode == "app" then
        ctx.text(D, "GENERAL & UPDATES", 34, 116, 17, T.accent, 360, false, true)
        for i = 1, math.min(5, count) do
            Data.prt_draw_row(D, T, blur_key, p_key, w, rows[i], 142 + (i - 1) * 76, 66, i == sel_row, locked, ctx)
        end
        if count > 5 then
            ctx.text(D, "DANGER ZONE", 34, 532, 17, T.danger, 360, false, true)
            for i = 6, count do
                Data.prt_draw_row(D, T, blur_key, p_key, w, rows[i], 558 + (i - 6) * 76, 66, i == sel_row, locked, ctx)
            end
        end
    else
        local list_top = 124
        if locked and mode ~= "phone" and mode ~= "report" and mode ~= "custom_img" then
            ctx.draw_card_box(D, T, blur_key, p_key, w, 32, 118, 554, 52, 12, T.panel, true)
            D.shape("lock", 54, 134, 20, 20, T.coral)
            ctx.text_mid(D, "Locked by " .. ctx.active_preset_label() .. " \226\128\162 switch Preset to Default", 84, 144, 19, T.coral, 480, false, false)
            list_top = 186
        end
        for i = 1, count do
            Data.prt_draw_row(D, T, blur_key, p_key, w, rows[i], list_top + (i - 1) * 78, 66, i == sel_row, locked, ctx)
        end
    end

    local cur_row = rows[sel_row]
    if mode ~= "home" and cur_row ~= nil then
        Data.prt_draw_footer_card(D, T, blur_key, p_key, w, cur_row, ctx)
    end

    local back_lbl = if mode == "home" then "Close" else "Back"
    local nav_hint = if cur_row ~= nil and cur_row.kind == "choice" then
        (if ctx.last_kb then ("Left/Right: Change  \226\128\162  Enter: Next  \226\128\162  Esc: " .. back_lbl) else ("D-Pad: Change  \226\128\162  A: Next  \226\128\162  B: " .. back_lbl))
    elseif cur_row ~= nil and cur_row.kind == "toggle" then
        (if ctx.last_kb then ("Enter: Toggle  \226\128\162  Esc: " .. back_lbl) else ("A: Toggle  \226\128\162  B: " .. back_lbl))
    elseif cur_row ~= nil and cur_row.kind == "sub" then
        (if ctx.last_kb then ("Enter: Open  \226\128\162  Esc: " .. back_lbl) else ("A: Open  \226\128\162  B: " .. back_lbl))
    else
        (if ctx.last_kb then ("Enter: Select  \226\128\162  Esc: " .. back_lbl) else ("A: Select  \226\128\162  B: " .. back_lbl))
    ctx.text_center(D, nav_hint, w / 2, 1048, 16, T.muted, false)
end

return Data
