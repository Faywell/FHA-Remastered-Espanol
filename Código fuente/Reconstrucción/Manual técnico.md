# Reconstrucción y auditoría de la traducción al español

## Qué se conserva

- `Recursos en crudo` conserva los extraídos y el parche comunitario de referencia. Para una futura prueba, copia manualmente la instalación de Lance 1.0.4.729. La recompilación desde el EXE publicado funciona sin la copia del juego.
- `Código fuente` contiene el instalador Win32 de la traducción, lectores y escritores, recetas de gráficos, textos por lote y glosario. La traducción se recompila desde esta carpeta con herramientas reutilizables del entorno.
- `Partida de prueba al 100 %` contiene el ZIP existente y el perfil aislado con la partida en su ruta nativa. El ZIP de `Producto terminado` permanece en su sitio. Una futura prueba debe redirigir `USERPROFILE`, `LOCALAPPDATA` y `APPDATA` al perfil aislado antes de abrir el ejecutable. Nunca copiar el guardado sobre el perfil personal sin autorización.

| Entrega conservada | SHA-256 |
| --- | --- |
| `Producto terminado/Fate-hollow-ataraxia-ES.exe` | `99a4c91d3841f369f01017b61bf63632c52400c24dd33294b9033f054972c15e` |
| ZIP de partida de prueba | `d1d5d08f0f344cb9b00f918e8cc87db3b488d7716cfbfa429a6032f9f8b9e083` |
| `udat_rel.bin` | `866431f934b5d5f8ecdfe9792d4656ceb31ec50ff8565141c7548b9893eea5fb` |

## Reconstrucción rápida del instalador en español

Ejecutar desde la raíz. MSVC x64, el SDK de Windows y el Python portátil de la ruta indicada deben estar disponibles. `extraer_diferencias_entrega.py` usa `pefile` en ese entorno. Las ocho diferencias ya están incorporadas en el EXE final como recursos RCDATA 101–108. El extractor recupera los mismos bytes de la construcción validada y evita conservar copias adicionales de las diferencias o paquetes completos. Al reconstruir, la marca temporal del PE y la versión de las herramientas pueden cambiar su huella aunque coincidan sus ocho recursos.

```powershell
$raiz = (Get-Location).Path
$python = 'D:\Entornos CLI\Chatpgt\Herramientas\Instaladas\Recompilacion\python\Scripts\python.exe'
$zona = Join-Path $raiz 'Temporales'
$deltas = Join-Path $zona 'Diferencias publicadas'
& $python -B '.\Código fuente\extraer_diferencias_entrega.py' '.\Producto terminado\Fate-hollow-ataraxia-ES.exe' $deltas
if ($LASTEXITCODE) { throw 'Falló la extracción de las diferencias.' }
& '.\Código fuente\compilar_instalador.ps1' -Diferencias $deltas -Salida (Join-Path $zona 'Instalador español')
```

Para **editar** la traducción, se parte de los JSON en `Código fuente/Traducción` y de las recetas de rótulos que los acompañan. Se pueden materializar los ocho archivos publicados en una copia del original con el instalador como base de edición. `tablas_fate.py` lee y serializa tablas, `paquetes_fate.py` comprueba el índice FPD y extrae entradas, `construir_localizacion.py` construye el piloto editable y `construir_ranura_ck.py` ensambla la ranura final. Este último recibe el juego base, el piloto, las fuentes de edición, una salida, el códec EPK, FFmpeg y la tabla FPD. `diferencia_fpd.py ORIGINAL NUEVO DELTA --clave decryptKey.bin` genera cada delta a partir del archivo original y su resultado aprobado. El camino rápido de arriba recompila el estado publicado. Para ajustes de textos a partir de extraídos, comienza con `Recursos en crudo/Extraídos del original` y sus identificadores por contenedor. Una revisión editorial exige reconstruir y auditar solo los recursos que cambien.

## Cómo se organiza el juego y qué revisar

- El Remastered carga recursos FPD dentro de `obb`, además de `boot.dat` y `smashboot.dat` en la raíz. El índice del contenedor resuelve nombre, posición, tamaño empaquetado y tamaño expandido. Las tablas EPK se decodifican con la tabla de esta edición. Las filas principales son `DAT`, esquema en la segunda línea, campos separados por `::` y claves de texto que remiten a mensajes localizados. `root/data/kag` y `kag2` contienen guiones de eventos. Los flujos `.fcf` relacionan horarios, lugares y condiciones. Los recursos de interfaz incluyen componentes y capas GUTB y texturas WebP. Los minijuegos tienen sus propios paquetes `mge`.
- La traducción sustituye la ranura interna `ck` del selector por Español. `us` y la variante japonesa conservan su texto. Los rótulos `Español` del selector se muestran desde los otros idiomas. El parche principal modifica ocho archivos. Los nombres de técnicas, honoríficos y grafías se rigen por el glosario. Los recursos compartidos entre idiomas se conservaron cuando forman parte de la presentación original.
- `scene_data` relaciona identificador, guion, texto y miniatura. `scene_key` completa la asociación inversa y `scenemenu_data` coloca las entradas en la galería. Las tablas `map_data`, `map_place_data` y `map_chara_data` definen zonas, destinos y personajes. El título base tiene `btn_eclipse` y `to_eclipse`; el mapa usa las variantes `mp_emiya_ura` y `mp_huyuki_ura`. La galería tiene su propia pestaña. Las cuatro escenas restauradas tienen las claves `13place_0day_01`, `03`, `05` y `06`. La condición exacta de aparición del botón del mapa no se confirmó. El perfil generado al 100 % prueba el acceso por galería y no equivale a una partida completada orgánicamente.
- La partida nativa utiliza `AppData/Local/typemoon/hollow/data/user/steam/<ID de perfil>/udat_rel.bin` para esta copia. Incluye configuración y ranuras. El guardado de prueba marca 255 escenas, 643 imágenes, 38 entradas musicales, 667 efectos, dos películas y 50 indicadores del catálogo. Se comprobó que el juego mostró dos ranuras al 100,0 % y Español. Para investigación del desbloqueo real conviene comparar con un guardado obtenido jugando.

## Controles para futuras revisiones

1. Cotejar los originales antes de generar o instalar. El español compara por huella y conserva su respaldo al reinstalar. Comprobar instalación, reinstalación y retirada en copia aislada de los ocho archivos. En convivencia, comprobar también las huellas de los dos paquetes de restauración.
2. Usar `auditar_ranura_ck.py` y `auditar_instalador.py` para medir la cobertura y detectar cambios en otros idiomas. La revisión final inventarió 2.150 recursos y cotejó 926 textos originales en inglés y japonés. Hubo 390 rótulos funcionales compartidos y cero desajustes en `uistring`. Los gráficos en chino de dos nombres de Hanafuda se resolvieron con sus variantes inglesas oficiales.
3. Las vocales acentuadas de Hanafuda y del Castillo usaban avances CJK de ancho completo. `fuentes_es.py` ajusta las métricas y la posición del glifo en dos fuentes para la ranura española. Se verificaron muestras representativas dentro de ambos minijuegos. La portada retro compartida conserva sus gráficos.
4. Mantener las cuatro tablas recuperadas y las entradas de atlas de `scene13` al cambiar la restauración. El catálogo por sí solo no traduce los títulos de galería. Se comprobaron 2.639 campos en esas escenas, incluidas 155 ventanas sin desborde en la tabla de 552 campos. La prueba con Lance reprodujo las cuatro escenas desde la galería. La compatibilidad de Steam y el desbloqueo natural del mapa de Eclipse siguen sin comprobarse.
5. Cambiar los modos y retirar la restauración conservando el parche español. Verificar reemplazo con un archivo dañado y otro ausente, cambio de modo con daños, recuperación tras una interrupción y conservación de originales y respaldos. Se realizaron estos ensayos con el motor incluido en el instalador de reparación en una instalación sintética. El juego no fue necesario para esos controles.
6. Hacer la preparación y el análisis por lotes antes de abrir el juego. Para comprobar la presentación reservar una sola apertura dirigida en una copia aislada. Si la revisión afecta fuentes, comprobar vocales con tilde y controles en al menos un texto de Hanafuda y otro del Castillo. Si afecta Eclipse, incluir una partida normal que permita comprobar el momento del desbloqueo.

## Inventario compacto de tablas y contenedores

Los conteos salen del índice de la instalación original. En EPK se cuentan las tablas comunes y las variantes `us` y `ck`. Las tablas de diálogos con nombres codificados se resumen por idioma. Las recetas editables conservan sus claves completas.

| Contenedor original | Entradas | EPK comunes | EPK us | EPK ck |
| --- | ---: | ---: | ---: | ---: |
| `boot.dat` | 17 | 0 | 0 | 0 |
| `mge00.bin` | 2307 | 0 | 0 | 0 |
| `mge01.bin` | 4169 | 0 | 0 | 0 |
| `pack00d.bin` | 1220 | 0 | 0 | 0 |
| `pack00m.bin` | 5344 | 472 | 454 | 454 |
| `pack01d.bin` | 18 | 0 | 0 | 0 |
| `pack10d.bin` | 6 | 0 | 0 | 0 |
| `pack11d.bin` | 2 | 0 | 0 | 0 |
| `pack12d.bin` | 4 | 0 | 0 | 0 |
| `pack13d.bin` | Formato distinto de FPD | — | — | — |
| `smash_dont_delete.bin` | Formato distinto de FPD | — | — | — |
| `smashboot.dat` | 236 | 9 | 1 | 1 |

### Tablas con nombre

- **Galería y sonido**. `bgm_data` (ck, común, us), `bgm_flag` (común), `picture_data` (común), `picture_flag` (común), `se_data` (común), `se_flag` (común), `sound_setting` (común).
- **Interfaz y presentación**. `popup_data` (ck, común, us), `statictext` (ck, común, us), `texture_category` (común), `texture_metadata` (común), `uiconst` (común), `uistring` (ck, común, us).
- **Mapa y progresión**. `correct_data` (común), `flaglist_data` (ck, común, us), `map_chara_data` (común), `map_data` (común), `map_place_data` (común), `scene_data` (común), `scene_key` (común), `scenemenu_data` (común).
- **Minijuegos**. `ir_item` (ck, común, us), `ir_quiz` (ck, común, us), `ir_quiz_voice` (común), `minigame_texture` (común), `quiz_oni` (ck, común, us).
- **Otras tablas con nombre**. `00rfassoq086a4vjq7as6k72pc` (ck, común, us), `02nkbvk34ce6ls2mun5u7mofbi` (ck, común, us), `02urc2e6ku2kt4io7f9tj14f48` (ck, común, us), `0309vk9oaum1uoact48cnnpue0` (ck, común, us), `055392cfa2l3ntpmgkjvogk1ml` (ck, común, us), `067tpscq984p7bo0k3dllg93v2` (ck, común, us), `07h27p7r9hn647h11jrmppprt9` (ck, común, us), `08nlbqk197s5i2338g2abmmmgf` (ck, común, us), `0924llrcqtgrvhasqou44o59lh` (ck, común, us), `09dakt4vmi5de6i8clfk06nvm8` (ck, común, us), `0a6dga6es9b1tj3vup4sm7i03h` (ck, común, us), `0bp1ncsb6eloknb6iofalpedca` (ck, común, us), `0cilrvob0t66sfdodfbtintb3s` (ck, común, us), `0cm8u754487sr1821uoj2at0lh` (ck, común, us), `0deavkbftc4l4c1k54ueavqtvk` (ck, común, us), `0dfbkl8qgblttaisfkas51jas0` (ck, común, us), `0dhgobg01e0kkkskbsm08mtlhq` (ck, común, us), `0dma3nln4gg8s6j13cdeunjflu` (ck, común, us), `0e48k71fsdomgcpo2k9299ump3` (ck, común, us), `0ebtofif818214qvjv82sfbs22` (ck, común, us), `0el4eobdsftuh1auapljefv6u2` (ck, común, us), `0fvurkc50pcbbuvned0b91lbsm` (ck, común, us), `0g7qt3eu439os3l9hrdnlbhrft` (ck, común, us), `0gc1p9qiss75kdsjtu9i1ghb1u` (ck, común, us), `0ggkc03kvkg88g7c46rhp1c1ds` (ck, común, us), `0huequrdghlbp2ib3bqitg70o2` (ck, común, us), `0hvnhicu6975351d65tc0embc1` (ck, común, us), `0i230iqaf7scv4354g34d6hkpg` (ck, común, us), `0j029fth7qb3ag9qibp96lbaq1` (ck, común, us), `0jjed3vps4t28e0nev4g18jdcf` (ck, común, us), `0jsdsjm6qiolfe6jducsqqobn5` (ck, común, us), `0k99ginb0r1cuuui8tho5dluqa` (ck, común, us), `0kppqljpnub22l5b33jtuqkl6r` (ck, común, us), `0lchvv1q8e6scujflnbgias90e` (ck, común, us), `0lggtfcain5mbtn99ik4mjed23` (ck, común, us), `0m1c694e6nuj7t92875ul9jj26` (ck, común, us), `0m2psfd8qvf06n9sja3e174cbe` (ck, común, us), `0nq8t98hptotlr9r6dlsepsa5k` (ck, común, us), `0ohde4nho07m3t2q82a3blotqj` (ck, común, us), `0pvqrlnf0an9aj0a27pmc5sdds` (ck, común, us), `0q680p7ibtgaiar3tfnsbpo92d` (ck, común, us), `0r1ctjj1maue7ju4dqboif2d2d` (ck, común, us), `0r3k760n5qfi6fssj8p55ftvk7` (ck, común, us), `0s75vtclekiaqenvlkqhoj5rd8` (ck, común, us), `0s7tl74g5l311umv72tdhggd87` (ck, común, us), `0t30elgo81ssm8dhe4d5ls5kro` (ck, común, us), `0t487vesr8k427cgc2hfo83tn8` (ck, común, us), `0tljdo6dotdl99q6r0969num1i` (ck, común, us), `0u6uc0a9hsquij8nvvhmlgkr0p` (ck, común, us), `0v78bc9j4is16atbbalsva7at0` (ck, común, us), `105qvi52bkbnu9rdhkssk8a6hb` (ck, común, us), `10vasogs1b64puhqe74bo3vbao` (ck, común, us), `12o508kg1odi8d8bvvr8r4d3a7` (ck, común, us), `12sj1g6f9bshe5il343a7m9hvl` (ck, común, us), `12utn9o21mlllo66gjam3nhihf` (ck, común, us), `1338fhroh3ngr3bkfmael0ps2s` (ck, común, us), `13dfi1ppvudp3csf9bvq1itm0s` (ck, común, us), `14dspl6686btm1qj8rq6mjid1k` (ck, común, us), `16j2urfgs0djoku64stcrknomb` (ck, común, us), `16t3at7bfdfsju7kmmtufii1uv` (ck, común, us), `1775t516gu0tf6k6sq2akjt7a0` (ck, común, us), `17au5g7okoor9bhlu9asbaelie` (ck, común, us), `186gs3ujhhipvjn13d1c42g8j0` (ck, común, us), `19cefoen0hbcnu9goc9mco3gei` (ck, común, us), `19e9sqdhtqn2n385rk9j1dk2kv` (ck, común, us), `19p5t7i0kg8knkms1nl2errqbj` (ck, común, us), `1an2vbtsqk1u99gc804lq9ij22` (ck, común, us), `1b4lrdptvdphep1mfc39g5269n` (ck, común, us), `1bo0mll4r8apvv0dq37irsff6l` (ck, común, us), `1c5n2odjm3nf3cg3h9abnpct88` (ck, común, us), `1cau0fifs105i6kgc79jn0ub96` (ck, común, us), `1d8t58fa10afv0ci87ogfqs1u5` (ck, común, us), `1dd0uerh60039jusedg7ujqcj4` (ck, común, us), `1e17j574nsudc2nqtjb54056s6` (ck, común, us), `1eeemv776jgpnji75srj2ugmhe` (ck, común, us), `1eijaapsrj38ac4i58cq5kih7t` (ck, común, us), `1epsvof391t5vgkrqs21tm1729` (ck, común, us), `1f6h5gti8kvklnc8nmiaruvj4r` (ck, común, us), `1f83rg6bf2p5la0h6uf8bmrt0r` (ck, común, us), `1fd3skee5d5kq6oqaqsi20bjh7` (ck, común, us), `1fkd4j297gu7419qb8kaf41f85` (ck, común, us), `1g72ub00cmc2mn8b7rmep1gl5k` (ck, común, us), `1gfmn6a17p7tn37pcvucb8evo9` (ck, común, us), `1i3esik7nkmvde4oa2odm9v7og` (ck, común, us), `1ipqej5dno9hlsl5g2c5uaalr2` (ck, común, us), `1isdpiju7bdna5lmiu64gkabse` (ck, común, us), `1jknb92cln8d21bhiig1irs1p0` (ck, común, us), `1jom642u2okpcii0nmhu4m3mpe` (ck, común, us), `1kn6nmc4pm6sijg4878lhr4vbt` (ck, común, us), `1lmfcq3005ok4n9kr357b50v2k` (ck, común, us), `1mbivpp8vnpo4c1bkqe0bmego8` (ck, común, us), `1mcqa7cmutl1cq8ttg3n1l82kq` (ck, común, us), `1mk7dvoi5qr1rbfh8lji9vnfqp` (ck, común, us), `1mmfntstd1m3gtoco2f9457eqb` (ck, común, us), `1olu09ckd5hhh34230pthhigc5` (ck, común, us), `1pdldo0vcr2ptg3i441ksdbid6` (ck, común, us), `1ptd9jojceqb91mc770n32nkbg` (ck, común, us), `1pvlk1o944bmg9v8hgh9c28gnn` (ck, común, us), `1quacuji991hqrduv0klhrijl7` (ck, común, us), `1rop2b107a3jf9lht2vimv0k65` (ck, común, us), `1svtitf351g1gn3brimq1ilkf1` (ck, común, us), `1t669ljoiul862stg5g2cc05f2` (ck, común, us), `1u4m9298p39a0kdgutug7um804` (ck, común, us), `1uo1ne3t3aunusbajtuad55vtm` (ck, común, us), `1v2cu05u0mhvvhvp9lffc8303d` (ck, común, us), `1vjsbaa79jadb3chc24qnee54t` (ck, común, us), `20102472hug47drbrq849l8ql2` (ck, común, us), `20uqcb0d071vb0dcoba0sd8r1a` (ck, común, us), `21e89letsa22a6dcmfscv54c82` (ck, común, us), `21g878sude6q92jj5vn0p4kn5v` (ck, común, us), `228p63us5mt0ib64rlcbdj9mbg` (ck, común, us), `22o0vuhdvcun31gpccmegrstg1` (ck, común, us), `24gktqa6bq0hkdom3s4pjejvvm` (ck, común, us), `25dmh2pfc8schfbb4c8uvhfql9` (ck, común, us), `25i9em67k9sc67fl1ojv27rgv3` (ck, común, us), `268cmodvd314m5p3gi74f45c4a` (ck, común, us), `26inr0ubj05il7fln4rqmfvm6d` (ck, común, us), `26nd93u56b2jaesf8mhcn9a73g` (ck, común, us), `270pptv5rtedgd0123n96c64aa` (ck, común, us), `277afqp16akppi9k0u21q3pkum` (ck, común, us), `288ffrbpak7lqbjkgmroaf4gjc` (ck, común, us), `28cmm1n0a8rsu6j7hj0o4dsf8r` (ck, común, us), `28efftgc8opkti8b8ndsrirhcl` (ck, común, us), `2aeeq51gheproei4n32m5mqv2a` (ck, común, us), `2bbu6uitm7dmoldo4vuvh66721` (ck, común, us), `2djuabifmg5jtda4ueqgstuhkk` (ck, común, us), `2dov5us8sk21tifihtjtcsadij` (ck, común, us), `2egg38ra1ve2edn91peqtbnf2t` (ck, común, us), `2fb45q051iueoa6m7it5lp2n2g` (ck, común, us), `2fhc4l5367q75imm779bfrsfv9` (ck, común, us), `2h1gqqnigrhi68o574b49b4j6e` (ck, común, us), `2hv5f4rgqh3e39l537ap9q4s37` (ck, común, us), `2i0tlhfdg1a8ctpih59h3582mn` (ck, común, us), `2i9sket02t757s204ikdk7invp` (ck, común, us), `2j7j1tglst1u9cf59lprsan5a3` (ck, común, us), `2jsue4q2c68lulb3d73rnk4gd9` (ck, común, us), `2jt9oetfdjou7evq3pqctq5o76` (ck, común, us), `2khumqrp1emcro1i070c58hos6` (ck, común, us), `2kj0iudot276j9i7i3dnc0ib98` (ck, común, us), `2l172go2sfgq730b50oit8krgr` (ck, común, us), `2lc8tpv03p01g3mnoae7vvee22` (ck, común, us), `2lo8esb76ogsk29gpdbu4i8opa` (ck, común, us), `2lprnbvgvfdhg3128jn8588js2` (ck, común, us), `2mdehlrvufr9ov5elq8h27ht64` (ck, común, us), `2n9mnjcc2ivubn8att4mp8ed0u` (ck, común, us), `2o0lv4pp5dvpfcvoj2o46etri7` (ck, común, us), `2odc44feoacai15hliuoo4rogr` (ck, común, us), `2oj9fphi4gbtn970vva2o3l6nl` (ck, común, us), `2p3kqd7jp84hli8gboc9unme2n` (ck, común, us), `2pftfl17j19n7gb7grqvgttk7v` (ck, común, us), `2qbo98tnmf7gq0sjh5a9070isv` (ck, común, us), `2qvsopnkeguojcs9nrlvlfq11a` (ck, común, us), `2sgmt5d3qpn5idt4mtad3r6a3f` (ck, común, us), `2sh3m1sfns3v84pcmse98e6e7d` (ck, común, us), `2st7ie527ied3ul6cd496oad47` (ck, común, us), `2taf5u7puaf6ebp7mmmkhem2l4` (ck, común, us), `2ti3kf2bpmscb2u1qli6sfpiej` (ck, común, us), `2uegga5f4uhnhrbivusko9eeer` (ck, común, us), `2upkbkc14l2uqeaa2t1ih4rbdr` (ck, común, us), `2uqrnpq5kjjs5hucjtsvnk8nka` (ck, común, us), `2v4g1e5vujq59qfimiekv0jogj` (ck, común, us), `30inc5kcdr5jrh02neqks1pfcq` (ck, común, us), `316vbg6n3m1eld0dm7dt6j66m4` (ck, común, us), `32jnoanb7fea5pr4ljmj30lj7b` (ck, común, us), `32ovahv8e4js2drpuvpr44haia` (ck, común, us), `32t1uok6j51j49q6irug6ahjva` (ck, común, us), `3444vtipiultdbj9qtu6jt1ce7` (ck, común, us), `348c4h6l919cmvqtfv1bfmqjf1` (ck, común, us), `34nvpr1f0r8na3nlrme1mk1geq` (ck, común, us), `34rtqpt7hju5a0i3brraq8jjob` (ck, común, us), `34uccdcrabosgk0in6tb9mmo15` (ck, común, us), `35bdnkaebuitf7d1vmsdvfbofa` (ck, común, us), `35jq3j2erjcdv0vmp4p719o8ht` (ck, común, us), `36gqpkt2cfu17lb10vihcfv40d` (ck, común, us), `36hikg3gl1uoikiuh8cnvppfak` (ck, común, us), `36ln3321rksrmtd6ohjqm1fpjb` (ck, común, us), `36pfpl28n034nv1h9ip8rjhueq` (ck, común, us), `36urv8g12tm753ftibckd7su1c` (ck, común, us), `36v46kqf8if71k0vnng9fpciec` (ck, común, us), `376alkks1q5qd4ohggmf3sjdq7` (ck, común, us), `3atss6l0d1cjei84nali1qqi00` (ck, común, us), `3b6oitjb5tfvgjoj2s64r8uueh` (ck, común, us), `3bfr0e5u4ippnfiiuk3qgvdfhh` (ck, común, us), `3bg0hknb690so9nl6uhi02755k` (ck, común, us), `3bgm5jmjv3im47l4ot8hvbfs68` (ck, común, us), `3bl8099fqlp49461kjho7eaeuu` (ck, común, us), `3bn622jc5j3iivdboos68gnt1s` (ck, común, us), `3bpjklbc8fq54puvvk2npb86c1` (ck, común, us), `3cqfedg09sk59kq5u7fm3m9irt` (ck, común, us), `3csui9esmilpf1cjdpn801s1qm` (ck, común, us), `3d1rgsi9hfpjilloh50fvma4vd` (ck, común, us), `3e8dvsbbbpkmipg6obvnbilola` (ck, común, us), `3e9js70r890pmv01pqulu7qhpk` (ck, común, us), `3edrn9f2pi5nqudbv9r02kp7i6` (ck, común, us), `3ej5arjucrlbl69ok0gfafpr1j` (ck, común, us), `3fj6cha9r138gredatnlcop9ba` (ck, común, us), `3h6q63qlog06q6jsgtb75e0gtb` (ck, común, us), `3j5qcj0k6ee0euc74sa0cm5n52` (ck, común, us), `3kvkspdcultmus5d1frsbgvehn` (ck, común, us), `3ltttnfqcp5ur2k2b23smmcaql` (ck, común, us), `3nti3r3srrg1ufsmtps4lc01ag` (ck, común, us), `3ol57e2smuu337cekuemhd71kt` (ck, común, us), `3pro7a4vc2n8ji1mi6fhv78csc` (ck, común, us), `3q4ftrsmhp1v5nb7iqm16at1sc` (ck, común, us), `3qpud0ci2h2k87psm4hiuvuoo3` (ck, común, us), `3r6ths0u233g4g8t5pequdop2e` (ck, común, us), `3rhuh69eifn7rot3mqufl29gfn` (ck, común, us), `3s26mif6nbecdobn4fbi3amr4t` (ck, común, us), `3sm4a9irhb2u6bd92d2jd3s0rs` (ck, común, us), `3t683gffe394p4e319o390p58h` (ck, común, us), `3tbf8kjvgk9433lvgsq9hfmc5r` (ck, común, us), `3u27liaj4vqhk2l9gkft5l1il0` (ck, común, us), `3u3k0u91s316pbnc2ho8bdo7fj` (ck, común, us), `3uboilfq09jq35v4a2sljpi6j0` (ck, común, us), `3uori3u05qe6aga7t7hu7o8u28` (ck, común, us), `3v5gu0qr19si5h67oi00jvfh2n` (ck, común, us), `3vm73ncotmtqq20ltgmh3npebf` (ck, común, us), `40b805iui327si3i3qd0jt2b3t` (ck, común, us), `40fsdkkc7fod5ibs2tke98siiq` (ck, común, us), `40m8tej6gp8p7rj6r8rvm53ovi` (ck, común, us), `40qst4pekahvoj1113ogp87lrb` (ck, común, us), `41bgn3p3pc8k6ltp2vumdr4afp` (ck, común, us), `42rv4i8df6msoob6v6al6l7tbp` (ck, común, us), `42vefhsdjbkurc9s3r6nq5ck9b` (ck, común, us), `433iuc9lc2b5i8elnlfip42pq1` (ck, común, us), `436bh182hmctta3b6hfnqdcs4l` (ck, común, us), `43k475vnj8t61ns7qem0ka8u3q` (ck, común, us), `43m1nd73960b55i6cv8esj1l37` (ck, común, us), `44dfetk86205d9l0k2p70j6c3h` (ck, común, us), `44qj2fgbonviholuhag8pu8ng9` (ck, común, us), `468budr1lrl64qv9hfp5t4pk0k` (ck, común, us), `46hree1qsogo6q6us9v41pu4n0` (ck, común, us), `46vh72l0dcdigg6cq8ne82m58p` (ck, común, us), `47m9vfkiard6lo4c74lsr5q9f0` (ck, común, us), `47u0i5evkjb60lhc11kjhemtjp` (ck, común, us), `488591pvsm0ond2f68q43pqs50` (ck, común, us), `49fhg6f2v9vr72m0l1gb2h6nno` (ck, común, us), `49junkpt8rffdkr4q4bbhdf88d` (ck, común, us), `4al8o2k2aao82j2ros62cejajn` (ck, común, us), `4atc39p63lps49e5n0r7grfpcp` (ck, común, us), `4ath2gb48643j0mkp3tb2qqj5i` (ck, común, us), `4b97lf7cn4pegi7guhebho7fhh` (ck, común, us), `4bqknamuqgjuemcmg48aac4d6s` (ck, común, us), `4dduvmbg8tkvk6sidlmb3ufc31` (ck, común, us), `4dduvse49lmggmi9f2hqihqejp` (ck, común, us), `4diichh38fppi406sq82n7pshi` (ck, común, us), `4ekfhpff5jph9mb10oahrb7vjk` (ck, común, us), `4enr2eq0rgl8up0jkbfg9vjaa4` (ck, común, us), `4g7tthsvikj9eupf8jqeak2tv0` (ck, común, us), `4gfbfbn4i4p83oabiqqa3jnlo1` (ck, común, us), `4gvmi12u1b61lt0p6k4aplp787` (ck, común, us), `4h3qkekrle62nckfhkn4eu02mc` (ck, común, us), `4iee1vqckl4lltjdgo59g3u0mr` (ck, común, us), `4iumc74uh80i06ft0nlsncd43p` (ck, común, us), `4jggecm2s6cbb735ttb45fak9u` (ck, común, us), `4jrtkpjfmv8rrru07vj4bqkb4v` (ck, común, us), `4kov9uodmfd568dnf2n9rn1vpt` (ck, común, us), `4mgt77cvrdbp96qlhama9o0mn0` (ck, común, us), `4n14ai28e7mp5anfe7aqu202pf` (ck, común, us), `4nhcjicj1imu5v85f74t8uj3fs` (ck, común, us), `4nt76echfsfe8c7rmrpmpli3u2` (ck, común, us), `4nta32o1j3h78huhujtbsrp1cl` (ck, común, us), `4p3ppko4g0qi29d2j9e93opmnf` (ck, común, us), `4qnm7dfbedt6mcoqgqm1cb024b` (ck, común, us), `4rlr5p3ojmp3s8dvj3i2pk3rst` (ck, común, us), `4s4c515nglonb1a8j1qa3ngbro` (ck, común, us), `4smrcf3b47v6kmmvek2esabi5n` (ck, común, us), `4srpcang4drd31p2frat56b4kl` (ck, común, us), `4t7ghkovbsqs65vkv86sut63ai` (ck, común, us), `4uetii6o8186sa36djeh3a07bk` (ck, común, us), `4uj0jd3no6u5l8rj8k08r73nol` (ck, común, us), `4uni4t43ijkm18mkqv5aipmv42` (ck, común, us), `4vkqcs5c1tnk1jdpfa9co6ovq2` (ck, común, us), `50njcaud4hg8s21dlsortcgu70` (ck, común, us), `50qmkchl5asb5jkk0hvd7bjrua` (ck, común, us), `5198uvnogesublqbb108r07al1` (ck, común, us), `51a9m3pfa4a8k1ipfk0t61fbm3` (ck, común, us), `51d2gshgsj9fob9qrdhpo25u6f` (ck, común, us), `51q9u587sbi6u1tdk3e325rhf7` (ck, común, us), `52l7qnkp5une8cuakr6rb6m2fm` (ck, común, us), `53162fvbon0ffb02noqp8d80mg` (ck, común, us), `54pegp8npa73k3qfgmmth9vh23` (ck, común, us), `55aric3eb0r2k2qqefcqvdo9ee` (ck, común, us), `55krqiqg5akp0tgdvd83l5j6u7` (ck, común, us), `55ljb765uman3m939ekt60jb1d` (ck, común, us), `565gmufloh8uooli1empehhrql` (ck, común, us), `5660qi4qd5jqcpcsj6kkqv1frg` (ck, común, us), `56hesetaf2g72hdf1gtlhmmnnf` (ck, común, us), `56jnklgl3nm34g2h62hpj56khs` (ck, común, us), `56sdivtk8g7955i8k0jntde0ce` (ck, común, us), `56u86h08i0m0llnhnkhjjiqehn` (ck, común, us), `5791hei8asoqjh7mn6u77fblet` (ck, común, us), `57cnvl24cit2ut9ei2jrrkk9kl` (ck, común, us), `57pn4n8t0tgfheqoo37uokqj0l` (ck, común, us), `57v3a2juo6nfnev4cb2g0pkrtf` (ck, común, us), `582hu5cfpkf47eut4aa7skr0es` (ck, común, us), `586ldftof5k5h6cautus69g81s` (ck, común, us), `58epp07odbshr80ba2nd8l4ake` (ck, común, us), `58fu4r9f09oma1232r211lh4l8` (ck, común, us), `5a3cl4ofedto507suldvrrsuhh` (ck, común, us), `5bf69hnnhqv8gj52coarhj7pro` (ck, común, us), `5bhjhq72nnm2eg1ko7ednhugkf` (ck, común, us), `5c1bnqo8i5kp50nh0he55p5pqq` (ck, común, us), `5clev560rb0n1sv6kr1incq2ot` (ck, común, us), `5dmclpf959je2dvrjervqjaubv` (ck, común, us), `5ek45mttf83ou0qtfhl6e6df8l` (ck, común, us), `5eovd4l68rqu8bhseu633b363d` (ck, común, us), `5f58ak1nbobhh7rqhc1437sa57` (ck, común, us), `5ffcdc6237ukfu18rnnunfe45f` (ck, común, us), `5fuji1qnlng2slsudkv115i893` (ck, común, us), `5gpib0ovfnm8ud0he0nsj497vh` (ck, común, us), `5grc4o7jpe702bhuf5h33vg0ns` (ck, común, us), `5irc0h2n8obvbl6huv78bvtam4` (ck, común, us), `5j3ou22omt3bc63lua4dcf5rj4` (ck, común, us), `5j4jbn47oonuaovu23bogoo0pa` (ck, común, us), `5knkbk3mojgc50o4nq5jcsspab` (ck, común, us), `5l28b0m187svrpn8ki207vnsgk` (ck, común, us), `5miuj0ehhtjl2bi6tgqv03im68` (ck, común, us), `5n5dp54stb58s0ab5c3b4t8lv4` (ck, común, us), `5o4tci0s1o1pmih8j941acjgsq` (ck, común, us), `5ok2l6cmm3e8m5fcvvjs7eg8cn` (ck, común, us), `5pb92l7q7o1fvqdrhscbn1vjpr` (ck, común, us), `5qdkttij0lgcku05kdr266e7hi` (ck, común, us), `5r4l16kc2i5bb010cgbq5op93v` (ck, común, us), `5rji9r85i7h7a26qad1l01ivbi` (ck, común, us), `5shakt1t337hc613b35mi9uvhq` (ck, común, us), `5t0ah2uius8ss481i5oq055u3q` (ck, común, us), `5uj9plba38rpg579vns9161k0c` (ck, común, us), `5utqt3p6hku5m76u3lc9aioqpq` (ck, común, us), `5v22ein6m4nc3urvri6ib0vpt3` (ck, común, us), `5v5klel950jk49s6apht47obs4` (ck, común, us), `5v9jo8dvb8340ketunpquom8pj` (ck, común, us), `5vn5hpk2v1debdqmkvo0dgvmo8` (ck, común, us), `60iqf5thrhu1obf9s77nadt951` (ck, común, us), `61b8ou485rlnfu7p7mr0qjae49` (ck, común, us), `62lrg06lge70sjk64fld535qb7` (ck, común, us), `62nnps5r1tnu7lmjuq0ct2v1dl` (ck, común, us), `63nnqhr9l8mp6m9jk0rli737p4` (ck, común, us), `649bj1bdphs5f160f9f4gnq654` (ck, común, us), `66k36b21jkfr5hu3bduaumf49r` (ck, común, us), `67ukb7lmhr8mvvtetd4im0aa1p` (ck, común, us), `682nso6hvlvkirj7pvp44hcig0` (ck, común, us), `68ama1a7d76hdajdpce3ku0h88` (ck, común, us), `68ja7a83atqtuaos0kh3p1jfit` (ck, común, us), `68sgtc4n266472e4oc6q6i1f42` (ck, común, us), `69kb1povrihranvc34rpo054ea` (ck, común, us), `6a72153bq2g0bfgim3dnq1u4jb` (ck, común, us), `6btbc9sf1pi7fmd5qebvr9ggf8` (ck, común, us), `6c1an84l3tltgi77ksboi76ld2` (ck, común, us), `6ckcfb6n5mnvnkff7s6obbnglt` (ck, común, us), `6dqcshrvriv9p4pnbjr3bfjes0` (ck, común, us), `6e2ta8b06a2bo6o2ovulrtdf7v` (ck, común, us), `6ercrteteva099p309han8opnq` (ck, común, us), `6hi5du72j2me871mcailcke6v4` (ck, común, us), `6i9r0kf89d8l2ubpddnhni01j9` (ck, común, us), `6iknp19pdgi16dcv7uk9i6sk23` (ck, común, us), `6ipol7dlcdjg4k19tv90hejtba` (ck, común, us), `6iquraajscmahj0csqc0op9ebf` (ck, común, us), `6ki04e3j14a1llprjatdc9sqm6` (ck, común, us), `6kvaqm68cp0525uv8jv928csg5` (ck, común, us), `6ljqauv19mc5ugu9rkagrebhv8` (ck, común, us), `6m4v71sn3ank620lr3m5qkro58` (ck, común, us), `6o260q36btpoa1j9r35i0j1tab` (ck, común, us), `6o847t26icespmqajj6dbrb7vb` (ck, común, us), `6p8vogp2hpbq8qhs1p122jq51e` (ck, común, us), `6p9gi36787erhfsjs0t9gpfmvk` (ck, común, us), `6qer0smvmcjlggn0jge9totlt6` (ck, común, us), `6qsqunnke4pj339cq93kurfgmu` (ck, común, us), `6r0q81g7iev406nkismipk9pja` (ck, común, us), `6rnc3s9795hu96gvbccolqkurt` (ck, común, us), `6shr98doje71in3s6j5u8enp4m` (ck, común, us), `6sqkmetn30125a6i1hjpt638g9` (ck, común, us), `6t57snk9vmo0d2bdtb51nglcj2` (ck, común, us), `6tcr5ar0qce4keq8dob7cfsctg` (ck, común, us), `6u496g03egmvrtenek91tjbqsg` (ck, común, us), `6v8aj7vfhop9e9nev9mpm6vsoc` (ck, común, us), `705o4gfd22h853sesebarpoksc` (ck, común, us), `7061kh64p9uubi9a8r1gc60t5a` (ck, común, us), `70mmrb5bemedn6e4c5s6ai472g` (ck, común, us), `70p79ab9uvnvm0kvmji13e02jg` (ck, común, us), `70vf9j985ueph9i6ibo1c38b9t` (ck, común, us), `714kqh8h9h8imbbajse9fedkrr` (ck, común, us), `71l2gsndklaujft2ina4sjtj13` (ck, común, us), `727t6ki35rcja0cvt0v2csen1q` (ck, común, us), `727ttqav3hv7on0ra2vvnc7ocr` (ck, común, us), `72ikhr3m8p1koftlk4v1de4f5e` (ck, común, us), `72isnb7vpt1kco04r749lo7ce4` (ck, común, us), `73so2eondt6dqdi0kr848aeppi` (ck, común, us), `748p1tmj8ehl3slidp7tcak138` (ck, común, us), `74d8b4d600l83llv251rsk63lr` (ck, común, us), `74dt5n077j2p1ngmckdcu7a1ca` (ck, común, us), `74ka9p8jraqds59k98apkki4ik` (ck, común, us), `74kbr6fa4otl7affv2fvo0sc1h` (ck, común, us), `750queh8djtvpna9fkpr6c7sel` (ck, común, us), `767dbvfkfmuufalqaeg043hfpj` (ck, común, us), `767dtsnnsfhodfh1mva1p28nck` (ck, común, us), `76dmmv6l41aq3c6abvfupc7a9s` (ck, común, us), `76fcc1sljmamgh9vprvtpl0i39` (ck, común, us), `770rqi63auilm2sg3c3gi5plli` (ck, común, us), `78es6vnupgh78akjqcvtr91mhi` (ck, común, us), `78evcnri4hip13dt6voic7ga4m` (ck, común, us), `790rm4f54fc2n19uf8k6acjc3o` (ck, común, us), `797pbsfj6lembo2bfr6s3mpie9` (ck, común, us), `798gosfhfufpje6s3m6bt1sv2u` (ck, común, us), `79ilqjvm3cm13g0f9ijrnfmi0p` (ck, común, us), `79m3373l7slppa6g0bba7ac0b7` (ck, común, us), `79v7oj9eavgha1p3udoaltlpj8` (ck, común, us), `7a7ubjf8t3e9nt898t0c56gj5p` (ck, común, us), `7acs0i2c3fepkf2ggrb2fkeuho` (ck, común, us), `7boisehm98uumj8v7ngpr2jeb2` (ck, común, us), `7dfidmghql6gpgtajk04enjjja` (ck, común, us), `7dgh6jdjmuq222q0n432v151q4` (ck, común, us), `7e5rilojuoufp7b95fhr8v2tm9` (ck, común, us), `7e6eh6svvas31mee01k5tcu5sb` (ck, común, us), `7f7b1r5kdgtumg5m0lkdk6iij1` (ck, común, us), `7f83bgn1djjvq58osl96bdtdoi` (ck, común, us), `7gab2u3cjhe0lr2bkorp2423ho` (ck, común, us), `7gih4bshg078fqg1cckt8262f6` (ck, común, us), `7gkgs5kqu1v4jq5dt4p7a38unt` (ck, común, us), `7gkooopgqdb6tian7t2hdktl2j` (ck, común, us), `7h818nu9873p10v5rg6vpehve7` (ck, común, us), `7hatv8k9002qpitmd6j8rqb576` (ck, común, us), `7huj0fgrsa3fam4d0ol4ppdqqp` (ck, común, us), `7i1svjagd53p521mbd8ba51mkl` (ck, común, us), `7j3vk9c717il8ia6mchs57d27a` (ck, común, us), `7jc530n36eitj8hdpp2kcalgjj` (ck, común, us), `7k5m32c7b89ckniuqsjr8cofec` (ck, común, us), `7kjtfv6kt0ub20rt1odvahpe5r` (ck, común, us), `7l9neaesbal4641cse0t7r1svn` (ck, común, us), `7m7no3800iflhcf25av476o451` (ck, común, us), `7mjv2n66dcai8jngaf502euimn` (ck, común, us), `7n0fcromg8i3k79dg0vrrrg0pp` (ck, común, us), `7nf9lcgj6e0f7v3nocca1qsbs0` (ck, común, us), `7ogt46tbheo24jfnhnmc8d15c1` (ck, común, us), `7oj6ctcjgt1087s8iarfmmintk` (ck, común, us), `7oj7e43vjesa13o8rhc69c2gk6` (ck, común, us), `7pr4v345n3au28nouqh11p5vo6` (ck, común, us), `7q9tf4etse68htlh5vllmhr0t4` (ck, común, us), `7s4aq5n6vdkirehkptacdputud` (ck, común, us), `7t0pqsj5resakap392kiokli71` (ck, común, us), `7t23j5rrt5n1ghk4r6eor8uu2m` (ck, común, us), `7t2b75v8kk89ehi3lhgkafl0vq` (ck, común, us), `7tcpv74tlui21c13drpm34j2k1` (ck, común, us), `7tf3b122d61mv6bdnrct1vnfad` (ck, común, us), `7tv4jcqdcngs3e99eoqkijtm9p` (ck, común, us), `7usbmuigq3hsoq7drjunn61sc8` (ck, común, us).

Tablas con nombre codificado por idioma: ck 1, común 9, us 1.

### Las 27 tablas españolas de restauración

Todas las filas pertenecen a `root/data/locale/ck/epk/`. La receta contiene también las huellas de origen y destino para reproducir cada tabla.

| Tabla | Campos en la receta |
| --- | ---: |
| `0924llrcqtgrvhasqou44o59lh.epk` | 552 |
| `0jsdsjm6qiolfe6jducsqqobn5.epk` | 137 |
| `12utn9o21mlllo66gjam3nhihf.epk` | 207 |
| `1eeemv776jgpnji75srj2ugmhe.epk` | 944 |
| `1fkd4j297gu7419qb8kaf41f85.epk` | 484 |
| `28cmm1n0a8rsu6j7hj0o4dsf8r.epk` | 810 |
| `2djuabifmg5jtda4ueqgstuhkk.epk` | 371 |
| `2egg38ra1ve2edn91peqtbnf2t.epk` | 148 |
| `2jsue4q2c68lulb3d73rnk4gd9.epk` | 144 |
| `2odc44feoacai15hliuoo4rogr.epk` | 7 |
| `2taf5u7puaf6ebp7mmmkhem2l4.epk` | 223 |
| `3edrn9f2pi5nqudbv9r02kp7i6.epk` | 200 |
| `3nti3r3srrg1ufsmtps4lc01ag.epk` | 368 |
| `3q4ftrsmhp1v5nb7iqm16at1sc.epk` | 991 |
| `47u0i5evkjb60lhc11kjhemtjp.epk` | 242 |
| `49fhg6f2v9vr72m0l1gb2h6nno.epk` | 18 |
| `4b97lf7cn4pegi7guhebho7fhh.epk` | 188 |
| `4gfbfbn4i4p83oabiqqa3jnlo1.epk` | 201 |
| `4h3qkekrle62nckfhkn4eu02mc.epk` | 188 |
| `4nhcjicj1imu5v85f74t8uj3fs.epk` | 401 |
| `4uj0jd3no6u5l8rj8k08r73nol.epk` | 117 |
| `51a9m3pfa4a8k1ipfk0t61fbm3.epk` | 333 |
| `53162fvbon0ffb02noqp8d80mg.epk` | 765 |
| `5o4tci0s1o1pmih8j941acjgsq.epk` | 560 |
| `6c1an84l3tltgi77ksboi76ld2.epk` | 450 |
| `7jc530n36eitj8hdpp2kcalgjj.epk` | 97 |
| `statictext.epk` | 481 |

### Puntos de control de esta revisión

- Las ocho diferencias extraídas del EXE en español coincidieron byte por byte con las de la última compilación validada. Se reconstruyeron los dos instaladores en rutas separadas de `Producto terminado` antes de retirar los temporales.
- El perfil y el ZIP conservan la partida comprobada de 169.584 bytes. El ZIP superó el control de CRC.

### Relación entre tablas de texto y guiones

Este índice conserva la correspondencia hallada por contenido para la ranura inglesa. Busca el mismo nombre en la ranura española para cruzar entradas equivalentes. Cada referencia abreviada se resuelve bajo `root/data/kag/` o `root/data/kag2/`. Un guion que está en ambos se marca `kag y kag2`. La marca «sin vínculo» significa que el cotejo de esa edición no encontró un guion, no que la entrada se pueda borrar.

| EPK | Guiones vinculados |
| --- | --- |
| `00rfassoq086a4vjq7as6k72pc.epk` | `花札-normalイリヤ3.ks` (kag y kag2) |
| `02nkbvk34ce6ls2mun5u7mofbi.epk` | `柳洞寺・2日目-13.ks` (kag) |
| `02urc2e6ku2kt4io7f9tj14f48.epk` | `衛宮邸・3日目-17.ks` (kag y kag2) |
| `0309vk9oaum1uoact48cnnpue0.epk` | `zero花札-normal-ケイネス3win.ks` (kag y kag2) |
| `055392cfa2l3ntpmgkjvogk1ml.epk` | `衛宮邸・夜マップ-09.ks` (kag y kag2) |
| `067tpscq984p7bo0k3dllg93v2.epk` | `花札-normalカレン3.ks` (kag y kag2) |
| `07h27p7r9hn647h11jrmppprt9.epk` | `絵馬023.ks` (kag y kag2) |
| `08nlbqk197s5i2338g2abmmmgf.epk` | `zero花札-normal-extra6.ks` (kag y kag2) |
| `0924llrcqtgrvhasqou44o59lh.epk` | `裏マップ-01.ks` (restauración) |
| `09dakt4vmi5de6i8clfk06nvm8.epk` | `絵馬029.ks` (kag y kag2) |
| `0a6dga6es9b1tj3vup4sm7i03h.epk` | `街編・2日目-21.ks` (kag) |
| `0bp1ncsb6eloknb6iofalpedca.epk` | `絵馬040.ks` (kag y kag2) |
| `0cilrvob0t66sfdodfbtintb3s.epk` | `学校・1日目-53.ks` (kag y kag2) |
| `0cm8u754487sr1821uoj2at0lh.epk` | `zero花札チュートリアル(前).ks` (kag y kag2) |
| `0deavkbftc4l4c1k54ueavqtvk.epk` | `カレン-01.ks` (kag) |
| `0dfbkl8qgblttaisfkas51jas0.epk` | `花札-normalイリヤ1.ks` (kag y kag2) |
| `0dhgobg01e0kkkskbsm08mtlhq.epk` | `街編・4日目-31.ks` (kag y kag2) |
| `0dma3nln4gg8s6j13cdeunjflu.epk` | `衛宮邸・夜マップ-13.ks` (kag) |
| `0e48k71fsdomgcpo2k9299ump3.epk` | `街編・2日目-24.ks` (kag y kag2) |
| `0ebtofif818214qvjv82sfbs22.epk` | `花札-normalバゼット3.ks` (kag y kag2) |
| `0el4eobdsftuh1auapljefv6u2.epk` | `学校・3日目-26.ks` (kag y kag2) |
| `0fvurkc50pcbbuvned0b91lbsm.epk` | `花札-normal三人娘3.ks` (kag y kag2) |
| `0g7qt3eu439os3l9hrdnlbhrft.epk` | `衛宮邸・1日目-15.ks` (kag) |
| `0gc1p9qiss75kdsjtu9i1ghb1u.epk` | `絵馬013.ks` (kag y kag2) |
| `0ggkc03kvkg88g7c46rhp1c1ds.epk` | `魔境編-08.ks` (kag y kag2) |
| `0huequrdghlbp2ib3bqitg70o2.epk` | `おみくじ運勢006.ks` (kag y kag2) |
| `0hvnhicu6975351d65tc0embc1.epk` | `おみくじ運勢011.ks` (kag y kag2) |
| `0i230iqaf7scv4354g34d6hkpg.epk` | `衛宮邸・夜マップ-03.ks` (kag y kag2) |
| `0j029fth7qb3ag9qibp96lbaq1.epk` | `街編・1日目-03.ks` (kag y kag2) |
| `0jjed3vps4t28e0nev4g18jdcf.epk` | `街編・4日目-19.ks` (kag y kag2) |
| `0jsdsjm6qiolfe6jducsqqobn5.epk` | `衛宮邸・夜マップ-16.ks` (kag y kag2) |
| `0k99ginb0r1cuuui8tho5dluqa.epk` | `魔境編-02.ks` (kag y kag2) |
| `0kppqljpnub22l5b33jtuqkl6r.epk` | `花札-normal言峰ED.ks` (kag y kag2) |
| `0lchvv1q8e6scujflnbgias90e.epk` | `学校・1日目-14.ks` (kag) |
| `0lggtfcain5mbtn99ik4mjed23.epk` | `夜編1-05.ks` (kag) |
| `0m1c694e6nuj7t92875ul9jj26.epk` | `街編・1日目-23.ks` (kag y kag2) |
| `0m2psfd8qvf06n9sja3e174cbe.epk` | `絵馬030.ks` (kag y kag2) |
| `0nq8t98hptotlr9r6dlsepsa5k.epk` | `花札-normal言峰1.ks` (kag y kag2) |
| `0ohde4nho07m3t2q82a3blotqj.epk` | `衛宮邸・2日目-18.ks` (kag y kag2) |
| `0pvqrlnf0an9aj0a27pmc5sdds.epk` | `街編・4日目-04.ks` (kag y kag2) |
| `0q680p7ibtgaiar3tfnsbpo92d.epk` | `学校・2日目-37.ks` (kag) |
| `0r1ctjj1maue7ju4dqboif2d2d.epk` | `花札-story3after.ks` (kag y kag2) |
| `0r3k760n5qfi6fssj8p55ftvk7.epk` | `柳洞寺・1日目-04.ks` (kag) |
| `0s75vtclekiaqenvlkqhoj5rd8.epk` | `zero花札-normal-ウェイバー6.ks` (kag y kag2) |
| `0s7tl74g5l311umv72tdhggd87.epk` | `花札-normal慎二1.ks` (kag y kag2) |
| `0t30elgo81ssm8dhe4d5ls5kro.epk` | `裏マップ-10.ks` (kag y kag2) |
| `0t487vesr8k427cgc2hfo83tn8.epk` | `絵馬019.ks` (kag y kag2) |
| `0tljdo6dotdl99q6r0969num1i.epk` | `花札-normalイリヤ6.ks` (kag y kag2) |
| `0u6uc0a9hsquij8nvvhmlgkr0p.epk` | `衛宮邸・夜マップ-23.ks` (kag y kag2) |
| `0v78bc9j4is16atbbalsva7at0.epk` | `zero花札-normal-龍之介3.ks` (kag y kag2) |
| `105qvi52bkbnu9rdhkssk8a6hb.epk` | `衛宮邸・2日目-20.ks` (kag y kag2) |
| `10vasogs1b64puhqe74bo3vbao.epk` | `衛宮邸・4日目-41.ks` (kag y kag2) |
| `12o508kg1odi8d8bvvr8r4d3a7.epk` | `おみくじ運勢010.ks` (kag y kag2) |
| `12sj1g6f9bshe5il343a7m9hvl.epk` | `街編・4日目-09.ks` (kag y kag2) |
| `12utn9o21mlllo66gjam3nhihf.epk` | `衛宮邸・夜開始-12.ks` (kag y kag2) |
| `1338fhroh3ngr3bkfmael0ps2s.epk` | `花札-normal桜6.ks` (kag y kag2) |
| `13dfi1ppvudp3csf9bvq1itm0s.epk` | `街編・1日目-08.ks` (kag y kag2) |
| `14dspl6686btm1qj8rq6mjid1k.epk` | `絵馬011.ks` (kag y kag2) |
| `16j2urfgs0djoku64stcrknomb.epk` | `zero花札-normal-ウェイバーED.ks` (kag y kag2) |
| `16t3at7bfdfsju7kmmtufii1uv.epk` | `夜編1-06.ks` (kag) |
| `1775t516gu0tf6k6sq2akjt7a0.epk` | `絵馬037.ks` (kag) |
| `17au5g7okoor9bhlu9asbaelie.epk` | `zero花札-normal-proto1.ks` (kag y kag2) |
| `186gs3ujhhipvjn13d1c42g8j0.epk` | `絵馬003.ks` (kag y kag2) |
| `19cefoen0hbcnu9goc9mco3gei.epk` | `花札-normal葛木ED.ks` (kag y kag2) |
| `19e9sqdhtqn2n385rk9j1dk2kv.epk` | `夜編1-02.ks` (kag y kag2) |
| `19p5t7i0kg8knkms1nl2errqbj.epk` | `柳洞寺・1日目-17.ks` (kag) |
| `1an2vbtsqk1u99gc804lq9ij22.epk` | `カレン-02.ks` (kag y kag2) |
| `1b4lrdptvdphep1mfc39g5269n.epk` | `花札-story4.ks` (kag y kag2) |
| `1bo0mll4r8apvv0dq37irsff6l.epk` | `学校・3日目-41.ks` (kag y kag2) |
| `1c5n2odjm3nf3cg3h9abnpct88.epk` | `街編・1日目-10.ks` (kag) |
| `1cau0fifs105i6kgc79jn0ub96.epk` | `絵馬038.ks` (kag) |
| `1d8t58fa10afv0ci87ogfqs1u5.epk` | `街・特別編-02.ks` (kag y kag2) |
| `1dd0uerh60039jusedg7ujqcj4.epk` | `絵馬009.ks` (kag y kag2) |
| `1e17j574nsudc2nqtjb54056s6.epk` | `街編・4日目-02.ks` (kag) |
| `1eeemv776jgpnji75srj2ugmhe.epk` | `裏マップ-03.ks` (restauración) |
| `1eijaapsrj38ac4i58cq5kih7t.epk` | `絵馬015.ks` (kag y kag2) |
| `1epsvof391t5vgkrqs21tm1729.epk` | `zero花札-normal-ケイネス3.ks` (kag y kag2) |
| `1f6h5gti8kvklnc8nmiaruvj4r.epk` | `柳洞寺・4日目-16.ks` (kag) |
| `1f83rg6bf2p5la0h6uf8bmrt0r.epk` | `衛宮邸・夜開始-13.ks` (kag y kag2) |
| `1fd3skee5d5kq6oqaqsi20bjh7.epk` | `真・冒頭-15.ks` (kag y kag2) |
| `1fkd4j297gu7419qb8kaf41f85.epk` | `真・冒頭-06.ks` (kag y kag2) |
| `1g72ub00cmc2mn8b7rmep1gl5k.epk` | `zero花札-normal-時臣1.ks` (kag y kag2) |
| `1gfmn6a17p7tn37pcvucb8evo9.epk` | `街編・2日目-04.ks` (kag) |
| `1i3esik7nkmvde4oa2odm9v7og.epk` | `zero花札-normal-切嗣1.ks` (kag y kag2) |
| `1ipqej5dno9hlsl5g2c5uaalr2.epk` | `衛宮邸・夜開始-10.ks` (kag) |
| `1isdpiju7bdna5lmiu64gkabse.epk` | `衛宮邸・夜マップ-15.ks` (kag y kag2) |
| `1jknb92cln8d21bhiig1irs1p0.epk` | `花札-normalバゼット6.ks` (kag y kag2) |
| `1jom642u2okpcii0nmhu4m3mpe.epk` | `魔境編-07.ks` (kag y kag2) |
| `1kn6nmc4pm6sijg4878lhr4vbt.epk` | `衛宮邸・夜マップ-24.ks` (kag) |
| `1lmfcq3005ok4n9kr357b50v2k.epk` | `衛宮邸・夜開始-18.ks` (kag) |
| `1mbivpp8vnpo4c1bkqe0bmego8.epk` | `魔境編-30.ks` (kag y kag2) |
| `1mcqa7cmutl1cq8ttg3n1l82kq.epk` | `魔境編-14.ks` (kag y kag2) |
| `1mk7dvoi5qr1rbfh8lji9vnfqp.epk` | `衛宮邸・4日目-04.ks` (kag y kag2) |
| `1mmfntstd1m3gtoco2f9457eqb.epk` | `おみくじ運勢007.ks` (kag y kag2) |
| `1olu09ckd5hhh34230pthhigc5.epk` | `柳洞寺・3日目-11.ks` (kag) |
| `1pdldo0vcr2ptg3i441ksdbid6.epk` | `街編・2日目-05.ks` (kag y kag2) |
| `1ptd9jojceqb91mc770n32nkbg.epk` | `夜編1-00.ks` (kag y kag2) |
| `1pvlk1o944bmg9v8hgh9c28gnn.epk` | `夜編2-04.ks` (kag) |
| `1quacuji991hqrduv0klhrijl7.epk` | `学校・1日目-52.ks` (kag) |
| `1rop2b107a3jf9lht2vimv0k65.epk` | `花札-normalバゼット1.ks` (kag y kag2) |
| `1svtitf351g1gn3brimq1ilkf1.epk` | `学校・4日目-07.ks` (kag y kag2) |
| `1t669ljoiul862stg5g2cc05f2.epk` | `学校・1日目-47.ks` (kag y kag2) |
| `1u4m9298p39a0kdgutug7um804.epk` | `ランサー港-06.ks` (kag y kag2) |
| `1uo1ne3t3aunusbajtuad55vtm.epk` | `花札-story8.ks` (kag y kag2) |
| `1v2cu05u0mhvvhvp9lffc8303d.epk` | `街編・2日目-08.ks` (kag y kag2) |
| `1vjsbaa79jadb3chc24qnee54t.epk` | `衛宮邸・3日目-16.ks` (kag y kag2) |
| `20102472hug47drbrq849l8ql2.epk` | `街編・3日目-17.ks` (kag y kag2) |
| `20uqcb0d071vb0dcoba0sd8r1a.epk` | `絵馬025.ks` (kag y kag2) |
| `21e89letsa22a6dcmfscv54c82.epk` | `zero花札-normal-切嗣ED.ks` (kag y kag2) |
| `21g878sude6q92jj5vn0p4kn5v.epk` | `真・冒頭-09.ks` (kag y kag2) |
| `228p63us5mt0ib64rlcbdj9mbg.epk` | `街・特別編-13.ks` (kag y kag2) |
| `22o0vuhdvcun31gpccmegrstg1.epk` | `衛宮邸・夜開始-04.ks` (kag) |
| `24gktqa6bq0hkdom3s4pjejvvm.epk` | `柳洞寺・3日目-04.ks` (kag) |
| `25dmh2pfc8schfbb4c8uvhfql9.epk` | `花札-normalカレンED.ks` (kag y kag2) |
| `25i9em67k9sc67fl1ojv27rgv3.epk` | `街編・1日目-16.ks` (kag y kag2) |
| `268cmodvd314m5p3gi74f45c4a.epk` | `zero花札-normal-プリヤチームED.ks` (kag y kag2) |
| `26inr0ubj05il7fln4rqmfvm6d.epk` | `zero花札-normal-extra6win.ks` (kag y kag2) |
| `26nd93u56b2jaesf8mhcn9a73g.epk` | `おみくじ運勢002.ks` (kag y kag2) |
| `270pptv5rtedgd0123n96c64aa.epk` | `街・特別編-05.ks` (kag y kag2) |
| `277afqp16akppi9k0u21q3pkum.epk` | `衛宮邸・1日目-06.ks` (kag y kag2) |
| `288ffrbpak7lqbjkgmroaf4gjc.epk` | `衛宮邸・1日目-01.ks` (kag) |
| `28cmm1n0a8rsu6j7hj0o4dsf8r.epk` | `裏マップ-06.ks` (restauración) |
| `28efftgc8opkti8b8ndsrirhcl.epk` | `ランサー港-09.ks` (kag y kag2) |
| `2aeeq51gheproei4n32m5mqv2a.epk` | `絵馬020.ks` (kag y kag2) |
| `2bbu6uitm7dmoldo4vuvh66721.epk` | `街編・2日目-18.ks` (kag y kag2) |
| `2djuabifmg5jtda4ueqgstuhkk.epk` | `裏マップ-07.ks` (kag y kag2) |
| `2dov5us8sk21tifihtjtcsadij.epk` | `魔境編-25.ks` (kag y kag2) |
| `2egg38ra1ve2edn91peqtbnf2t.epk` | `学校・1日目-18.ks` (kag y kag2) |
| `2fb45q051iueoa6m7it5lp2n2g.epk` | `学校・1日目-15.ks` (kag) |
| `2fhc4l5367q75imm779bfrsfv9.epk` | `真・冒頭-05.ks` (kag y kag2) |
| `2h1gqqnigrhi68o574b49b4j6e.epk` | `ランサー港-07.ks` (kag y kag2) |
| `2hv5f4rgqh3e39l537ap9q4s37.epk` | `真・冒頭-12.ks` (kag y kag2) |
| `2i0tlhfdg1a8ctpih59h3582mn.epk` | `花札-story1.ks` (kag y kag2) |
| `2i9sket02t757s204ikdk7invp.epk` | `衛宮邸・夜開始-00.ks` (kag) |
| `2j7j1tglst1u9cf59lprsan5a3.epk` | `衛宮邸・夜開始-06.ks` (kag) |
| `2jsue4q2c68lulb3d73rnk4gd9.epk` | `学校・4日目-14.ks` (kag y kag2) |
| `2jt9oetfdjou7evq3pqctq5o76.epk` | `絵馬026.ks` (kag y kag2) |
| `2khumqrp1emcro1i070c58hos6.epk` | `zero花札-normal-proto3lose.ks` (kag y kag2) |
| `2kj0iudot276j9i7i3dnc0ib98.epk` | `絵馬032.ks` (kag y kag2) |
| `2l172go2sfgq730b50oit8krgr.epk` | `衛宮邸・夜開始-15.ks` (kag y kag2) |
| `2lc8tpv03p01g3mnoae7vvee22.epk` | `衛宮邸・1日目-21.ks` (kag y kag2) |
| `2lo8esb76ogsk29gpdbu4i8opa.epk` | `花札-normal三人娘1.ks` (kag y kag2) |
| `2lprnbvgvfdhg3128jn8588js2.epk` | `zero花札-normal-雁夜6win.ks` (kag y kag2) |
| `2mdehlrvufr9ov5elq8h27ht64.epk` | `zero花札-normal-雁夜6.ks` (kag y kag2) |
| `2n9mnjcc2ivubn8att4mp8ed0u.epk` | `合宿編-00.ks` (kag y kag2) |
| `2o0lv4pp5dvpfcvoj2o46etri7.epk` | `学校・1日目-10.ks` (kag y kag2) |
| `2odc44feoacai15hliuoo4rogr.epk` | `絵馬036.ks` (kag y kag2) |
| `2oj9fphi4gbtn970vva2o3l6nl.epk` | `衛宮邸・4日目-35.ks` (kag y kag2) |
| `2p3kqd7jp84hli8gboc9unme2n.epk` | `魔境編-13.ks` (kag y kag2) |
| `2pftfl17j19n7gb7grqvgttk7v.epk` | `魔境編-20.ks` (kag y kag2) |
| `2qbo98tnmf7gq0sjh5a9070isv.epk` | `絵馬012.ks` (kag y kag2) |
| `2qvsopnkeguojcs9nrlvlfq11a.epk` | `魔境編-27.ks` (kag y kag2) |
| `2sgmt5d3qpn5idt4mtad3r6a3f.epk` | `zero花札-normal-龍之介6win.ks` (kag y kag2) |
| `2sh3m1sfns3v84pcmse98e6e7d.epk` | `絵馬004.ks` (kag y kag2) |
| `2st7ie527ied3ul6cd496oad47.epk` | `zero花札-normal-雁夜3.ks` (kag y kag2) |
| `2taf5u7puaf6ebp7mmmkhem2l4.epk` | `街編・1日目-04.ks` (kag y kag2) |
| `2ti3kf2bpmscb2u1qli6sfpiej.epk` | `夜編2-06.ks` (kag) |
| `2uegga5f4uhnhrbivusko9eeer.epk` | `衛宮邸・夜開始-26.ks` (kag y kag2) |
| `2upkbkc14l2uqeaa2t1ih4rbdr.epk` | `zero花札-normal-時臣3a.ks` (kag y kag2) |
| `2uqrnpq5kjjs5hucjtsvnk8nka.epk` | `柳洞寺・2日目-04.ks` (kag) |
| `2v4g1e5vujq59qfimiekv0jogj.epk` | `絵馬002.ks` (kag y kag2) |
| `30inc5kcdr5jrh02neqks1pfcq.epk` | `衛宮邸・1日目-11.ks` (kag y kag2) |
| `316vbg6n3m1eld0dm7dt6j66m4.epk` | `おみくじ運勢014.ks` (kag y kag2) |
| `32jnoanb7fea5pr4ljmj30lj7b.epk` | `zero花札-normal-proto3.ks` (kag y kag2) |
| `32ovahv8e4js2drpuvpr44haia.epk` | `絵馬027.ks` (kag y kag2) |
| `32t1uok6j51j49q6irug6ahjva.epk` | `衛宮邸・1日目-39.ks` (kag y kag2) |
| `3444vtipiultdbj9qtu6jt1ce7.epk` | `zero花札-normal-proto6lose.ks` (kag y kag2) |
| `348c4h6l919cmvqtfv1bfmqjf1.epk` | `柳洞寺・2日目-03.ks` (kag y kag2) |
| `34nvpr1f0r8na3nlrme1mk1geq.epk` | `花札-normalメイドED.ks` (kag y kag2) |
| `34rtqpt7hju5a0i3brraq8jjob.epk` | `花札-story2.ks` (kag y kag2) |
| `34uccdcrabosgk0in6tb9mmo15.epk` | `学校・4日目-06.ks` (kag) |
| `35bdnkaebuitf7d1vmsdvfbofa.epk` | `zero花札-normal-proto6.ks` (kag y kag2) |
| `35jq3j2erjcdv0vmp4p719o8ht.epk` | `zero花札-normal-ウェイバー3.ks` (kag y kag2) |
| `36gqpkt2cfu17lb10vihcfv40d.epk` | `zero花札-normal-切嗣3.ks` (kag y kag2) |
| `36hikg3gl1uoikiuh8cnvppfak.epk` | `学校・2日目-00.ks` (kag y kag2) |
| `36ln3321rksrmtd6ohjqm1fpjb.epk` | `花札-normalメイド6.ks` (kag y kag2) |
| `36pfpl28n034nv1h9ip8rjhueq.epk` | `衛宮邸・1日目-09.ks` (kag y kag2) |
| `36urv8g12tm753ftibckd7su1c.epk` | `学校・2日目-02.ks` (kag y kag2) |
| `36v46kqf8if71k0vnng9fpciec.epk` | `街編・4日目-21.ks` (kag) |
| `376alkks1q5qd4ohggmf3sjdq7.epk` | `魔境編-17.ks` (kag y kag2) |
| `3atss6l0d1cjei84nali1qqi00.epk` | `花札-story3.ks` (kag y kag2) |
| `3b6oitjb5tfvgjoj2s64r8uueh.epk` | `街編・2日目-14.ks` (kag y kag2) |
| `3bfr0e5u4ippnfiiuk3qgvdfhh.epk` | `zero花札-normal-extraED.ks` (kag y kag2) |
| `3bg0hknb690so9nl6uhi02755k.epk` | `街編・1日目-09.ks` (kag y kag2) |
| `3bgm5jmjv3im47l4ot8hvbfs68.epk` | `おみくじ説明.ks` (kag y kag2) |
| `3bl8099fqlp49461kjho7eaeuu.epk` | `zero花札-normal-proto3win.ks` (kag y kag2) |
| `3bn622jc5j3iivdboos68gnt1s.epk` | `おみくじ運勢008.ks` (kag y kag2) |
| `3bpjklbc8fq54puvvk2npb86c1.epk` | `ランサー港-08.ks` (kag y kag2) |
| `3cqfedg09sk59kq5u7fm3m9irt.epk` | `zero花札-normal-extra6lose.ks` (kag y kag2) |
| `3csui9esmilpf1cjdpn801s1qm.epk` | `夜編2-15.ks` (kag) |
| `3d1rgsi9hfpjilloh50fvma4vd.epk` | `花札-normal士郎6.ks` (kag y kag2) |
| `3e8dvsbbbpkmipg6obvnbilola.epk` | `衛宮邸・夜開始-17.ks` (kag) |
| `3e9js70r890pmv01pqulu7qhpk.epk` | `学校・3日目-25.ks` (kag) |
| `3edrn9f2pi5nqudbv9r02kp7i6.epk` | `衛宮邸・2日目-15.ks` (kag) |
| `3ej5arjucrlbl69ok0gfafpr1j.epk` | `学校・1日目-44.ks` (kag) |
| `3fj6cha9r138gredatnlcop9ba.epk` | `学校・2日目-35.ks` (kag) |
| `3h6q63qlog06q6jsgtb75e0gtb.epk` | `夜編2-21.ks` (kag y kag2) |
| `3j5qcj0k6ee0euc74sa0cm5n52.epk` | `衛宮邸・4日目-05.ks` (kag) |
| `3kvkspdcultmus5d1frsbgvehn.epk` | `学校・1日目-13.ks` (kag y kag2) |
| `3ltttnfqcp5ur2k2b23smmcaql.epk` | `真・冒頭-08.ks` (kag y kag2) |
| `3nti3r3srrg1ufsmtps4lc01ag.epk` | `魔境編-15.ks` (kag y kag2) |
| `3ol57e2smuu337cekuemhd71kt.epk` | `花札-normal凛ED.ks` (kag y kag2) |
| `3pro7a4vc2n8ji1mi6fhv78csc.epk` | `花札-normalカレン1.ks` (kag y kag2) |
| `3q4ftrsmhp1v5nb7iqm16at1sc.epk` | `カレン-06.ks` (kag y kag2) |
| `3qpud0ci2h2k87psm4hiuvuoo3.epk` | `花札-story7after.ks` (kag y kag2) |
| `3r6ths0u233g4g8t5pequdop2e.epk` | `街編・3日目-04.ks` (kag) |
| `3rhuh69eifn7rot3mqufl29gfn.epk` | `街編・1日目-15.ks` (kag y kag2) |
| `3s26mif6nbecdobn4fbi3amr4t.epk` | `魔境編-16.ks` (kag y kag2) |
| `3sm4a9irhb2u6bd92d2jd3s0rs.epk` | `真・冒頭-03.ks` (kag y kag2) |
| `3t683gffe394p4e319o390p58h.epk` | `衛宮邸・1日目-37.ks` (kag y kag2) |
| `3tbf8kjvgk9433lvgsq9hfmc5r.epk` | `柳洞寺・4日目-02.ks` (kag) |
| `3u27liaj4vqhk2l9gkft5l1il0.epk` | `zero花札-normal-プリヤチーム6.ks` (kag y kag2) |
| `3u3k0u91s316pbnc2ho8bdo7fj.epk` | `絵馬007.ks` (kag y kag2) |
| `3uboilfq09jq35v4a2sljpi6j0.epk` | `街編・3日目-44.ks` (kag) |
| `3uori3u05qe6aga7t7hu7o8u28.epk` | `花札-normal桜1.ks` (kag y kag2) |
| `3v5gu0qr19si5h67oi00jvfh2n.epk` | `柳洞寺・4日目-11.ks` (kag) |
| `3vm73ncotmtqq20ltgmh3npebf.epk` | `街編・1日目-07.ks` (kag) |
| `40b805iui327si3i3qd0jt2b3t.epk` | `カレン-03.ks` (kag y kag2) |
| `40fsdkkc7fod5ibs2tke98siiq.epk` | `衛宮邸・夜開始-11.ks` (kag y kag2) |
| `40m8tej6gp8p7rj6r8rvm53ovi.epk` | `おみくじ運勢013.ks` (kag y kag2) |
| `40qst4pekahvoj1113ogp87lrb.epk` | `ランサー港-01.ks` (kag) |
| `41bgn3p3pc8k6ltp2vumdr4afp.epk` | `魔境編-09.ks` (kag y kag2) |
| `42rv4i8df6msoob6v6al6l7tbp.epk` | `魔境編-34.ks` (kag) |
| `42vefhsdjbkurc9s3r6nq5ck9b.epk` | `ランサー港-10.ks` (kag y kag2) |
| `433iuc9lc2b5i8elnlfip42pq1.epk` | `柳洞寺・4日目-07.ks` (kag) |
| `436bh182hmctta3b6hfnqdcs4l.epk` | `学校・3日目-36.ks` (kag) |
| `43k475vnj8t61ns7qem0ka8u3q.epk` | `ランサー港-03.ks` (kag y kag2) |
| `43m1nd73960b55i6cv8esj1l37.epk` | `zero花札-normal-プリヤチーム6win.ks` (kag y kag2) |
| `44dfetk86205d9l0k2p70j6c3h.epk` | `衛宮邸・2日目-05.ks` (kag) |
| `44qj2fgbonviholuhag8pu8ng9.epk` | `街編・4日目-17.ks` (kag y kag2) |
| `468budr1lrl64qv9hfp5t4pk0k.epk` | `街編・2日目-19.ks` (kag y kag2) |
| `46hree1qsogo6q6us9v41pu4n0.epk` | `衛宮邸・3日目-03.ks` (kag y kag2) |
| `46vh72l0dcdigg6cq8ne82m58p.epk` | `魔境編-06.ks` (kag y kag2) |
| `47m9vfkiard6lo4c74lsr5q9f0.epk` | `zero花札-normal-proto6win.ks` (kag y kag2) |
| `47u0i5evkjb60lhc11kjhemtjp.epk` | `合宿編-10.ks` (kag y kag2) |
| `488591pvsm0ond2f68q43pqs50.epk` | `zero花札-normal-プリヤチーム1.ks` (kag y kag2) |
| `49fhg6f2v9vr72m0l1gb2h6nno.epk` | `魔境編-28.ks` (kag y kag2) |
| `49junkpt8rffdkr4q4bbhdf88d.epk` | `絵馬014.ks` (kag y kag2) |
| `4al8o2k2aao82j2ros62cejajn.epk` | `絵馬021.ks` (kag y kag2) |
| `4atc39p63lps49e5n0r7grfpcp.epk` | `衛宮邸・2日目-35.ks` (kag) |
| `4ath2gb48643j0mkp3tb2qqj5i.epk` | `zero花札-normal-ケイネスED.ks` (kag y kag2) |
| `4b97lf7cn4pegi7guhebho7fhh.epk` | `夜編2-08.ks` (kag y kag2) |
| `4bqknamuqgjuemcmg48aac4d6s.epk` | `柳洞寺・3日目-02.ks` (kag) |
| `4dduvmbg8tkvk6sidlmb3ufc31.epk` | `花札-normalメイド3.ks` (kag y kag2) |
| `4dduvse49lmggmi9f2hqihqejp.epk` | `zero花札-normal-プリヤチーム3win.ks` (kag y kag2) |
| `4diichh38fppi406sq82n7pshi.epk` | `魔境編-31.ks` (kag y kag2) |
| `4ekfhpff5jph9mb10oahrb7vjk.epk` | `夜編2-02.ks` (kag y kag2) |
| `4enr2eq0rgl8up0jkbfg9vjaa4.epk` | `衛宮邸・夜マップ-02.ks` (kag) |
| `4g7tthsvikj9eupf8jqeak2tv0.epk` | `夜編1-03.ks` (kag y kag2) |
| `4gfbfbn4i4p83oabiqqa3jnlo1.epk` | `カレン-04.ks` (kag y kag2) |
| `4gvmi12u1b61lt0p6k4aplp787.epk` | `学校・4日目-43.ks` (kag) |
| `4h3qkekrle62nckfhkn4eu02mc.epk` | `衛宮邸・夜マップ-22.ks` (kag y kag2) |
| `4iee1vqckl4lltjdgo59g3u0mr.epk` | `zero花札-normal-時臣ED.ks` (kag y kag2) |
| `4iumc74uh80i06ft0nlsncd43p.epk` | `絵馬018.ks` (kag y kag2) |
| `4jggecm2s6cbb735ttb45fak9u.epk` | `zero花札-normal-時臣3awin.ks` (kag y kag2) |
| `4jrtkpjfmv8rrru07vj4bqkb4v.epk` | `zero花札-normal-extra1.ks` (kag y kag2) |
| `4kov9uodmfd568dnf2n9rn1vpt.epk` | `花札-story7.ks` (kag y kag2) |
| `4mgt77cvrdbp96qlhama9o0mn0.epk` | `花札-normal臓硯3.ks` (kag y kag2) |
| `4n14ai28e7mp5anfe7aqu202pf.epk` | `夜編1-21.ks` (kag y kag2) |
| `4nhcjicj1imu5v85f74t8uj3fs.epk` | `街編・1日目-18.ks` (kag y kag2) |
| `4nt76echfsfe8c7rmrpmpli3u2.epk` | `合宿編-09.ks` (kag y kag2) |
| `4nta32o1j3h78huhujtbsrp1cl.epk` | `花札-normal言峰3.ks` (kag y kag2) |
| `4p3ppko4g0qi29d2j9e93opmnf.epk` | `柳洞寺・2日目-14.ks` (kag) |
| `4qnm7dfbedt6mcoqgqm1cb024b.epk` | `街編・1日目-21.ks` (kag y kag2) |
| `4rlr5p3ojmp3s8dvj3i2pk3rst.epk` | `花札-story4after.ks` (kag y kag2) |
| `4s4c515nglonb1a8j1qa3ngbro.epk` | `衛宮邸・夜マップ-19.ks` (kag y kag2) |
| `4smrcf3b47v6kmmvek2esabi5n.epk` | `花札-normal桜3.ks` (kag y kag2) |
| `4srpcang4drd31p2frat56b4kl.epk` | `裏マップ-11.ks` (kag y kag2) |
| `4t7ghkovbsqs65vkv86sut63ai.epk` | `zero花札-normal-龍之介1.ks` (kag y kag2) |
| `4uetii6o8186sa36djeh3a07bk.epk` | `夜編2-26.ks` (kag y kag2) |
| `4uj0jd3no6u5l8rj8k08r73nol.epk` | `衛宮邸・夜マップ-17.ks` (kag y kag2) |
| `4uni4t43ijkm18mkqv5aipmv42.epk` | `夜編2-14.ks` (kag y kag2) |
| `4vkqcs5c1tnk1jdpfa9co6ovq2.epk` | `柳洞寺・3日目-16.ks` (kag y kag2) |
| `50njcaud4hg8s21dlsortcgu70.epk` | `花札-normal三人娘ED.ks` (kag y kag2) |
| `50qmkchl5asb5jkk0hvd7bjrua.epk` | `花札-story2after.ks` (kag y kag2) |
| `5198uvnogesublqbb108r07al1.epk` | `zero花札-normal-時臣3bwin.ks` (kag y kag2) |
| `51a9m3pfa4a8k1ipfk0t61fbm3.epk` | `裏マップ-05.ks` (restauración) |
| `51d2gshgsj9fob9qrdhpo25u6f.epk` | `花札-storyED1.ks` (kag y kag2) |
| `51q9u587sbi6u1tdk3e325rhf7.epk` | `衛宮邸・夜マップ-14.ks` (kag y kag2) |
| `52l7qnkp5une8cuakr6rb6m2fm.epk` | `花札-normal士郎ED.ks` (kag y kag2) |
| `53162fvbon0ffb02noqp8d80mg.epk` | `衛宮邸・夜マップ-21.ks` (kag y kag2) |
| `54pegp8npa73k3qfgmmth9vh23.epk` | `衛宮邸・夜開始-14.ks` (kag y kag2) |
| `55aric3eb0r2k2qqefcqvdo9ee.epk` | `zero花札-normal-ケイネス6.ks` (kag y kag2) |
| `55krqiqg5akp0tgdvd83l5j6u7.epk` | `zero花札-normal-extra3win.ks` (kag y kag2) |
| `55ljb765uman3m939ekt60jb1d.epk` | `衛宮邸・2日目-51.ks` (kag) |
| `565gmufloh8uooli1empehhrql.epk` | `街編・2日目-09.ks` (kag y kag2) |
| `5660qi4qd5jqcpcsj6kkqv1frg.epk` | `おみくじ運勢016.ks` (kag y kag2) |
| `56hesetaf2g72hdf1gtlhmmnnf.epk` | `zero花札-normal-龍之介3win.ks` (kag y kag2) |
| `56jnklgl3nm34g2h62hpj56khs.epk` | `夜編1-25.ks` (kag y kag2) |
| `56sdivtk8g7955i8k0jntde0ce.epk` | `街編・1日目-17.ks` (kag y kag2) |
| `56u86h08i0m0llnhnkhjjiqehn.epk` | `学校・1日目-50.ks` (kag) |
| `5791hei8asoqjh7mn6u77fblet.epk` | `衛宮邸・1日目-40.ks` (kag y kag2) |
| `57cnvl24cit2ut9ei2jrrkk9kl.epk` | `衛宮邸・2日目-17.ks` (kag) |
| `57pn4n8t0tgfheqoo37uokqj0l.epk` | `花札-normal葛木1.ks` (kag y kag2) |
| `57v3a2juo6nfnev4cb2g0pkrtf.epk` | `花札-story6after.ks` (kag y kag2) |
| `582hu5cfpkf47eut4aa7skr0es.epk` | `花札-story5after.ks` (kag y kag2) |
| `586ldftof5k5h6cautus69g81s.epk` | `花札-story5.ks` (kag y kag2) |
| `58epp07odbshr80ba2nd8l4ake.epk` | `花札-normal葛木3.ks` (kag y kag2) |
| `58fu4r9f09oma1232r211lh4l8.epk` | `zero花札チュートリアル(後).ks` (kag y kag2) |
| `5a3cl4ofedto507suldvrrsuhh.epk` | `花札-normal三人娘6.ks` (kag y kag2) |
| `5bf69hnnhqv8gj52coarhj7pro.epk` | `絵馬017.ks` (kag y kag2) |
| `5bhjhq72nnm2eg1ko7ednhugkf.epk` | `衛宮邸・夜開始-19.ks` (kag) |
| `5c1bnqo8i5kp50nh0he55p5pqq.epk` | `学校・1日目-48.ks` (kag) |
| `5clev560rb0n1sv6kr1incq2ot.epk` | `zero花札-normal-雁夜1.ks` (kag y kag2) |
| `5dmclpf959je2dvrjervqjaubv.epk` | `魔境編-12.ks` (kag y kag2) |
| `5ek45mttf83ou0qtfhl6e6df8l.epk` | `夜編1-20.ks` (kag) |
| `5eovd4l68rqu8bhseu633b363d.epk` | `絵馬010.ks` (kag y kag2) |
| `5f58ak1nbobhh7rqhc1437sa57.epk` | `学校・4日目-11.ks` (kag y kag2) |
| `5ffcdc6237ukfu18rnnunfe45f.epk` | `夜編2-03.ks` (kag) |
| `5fuji1qnlng2slsudkv115i893.epk` | `絵馬024.ks` (kag y kag2) |
| `5gpib0ovfnm8ud0he0nsj497vh.epk` | `真・冒頭-01.ks` (kag y kag2) |
| `5grc4o7jpe702bhuf5h33vg0ns.epk` | `衛宮邸・夜マップ-06.ks` (kag y kag2) |
| `5irc0h2n8obvbl6huv78bvtam4.epk` | `絵馬035.ks` (kag y kag2) |
| `5j3ou22omt3bc63lua4dcf5rj4.epk` | `街編・2日目-15.ks` (kag y kag2) |
| `5j4jbn47oonuaovu23bogoo0pa.epk` | `衛宮邸・夜マップ-07.ks` (kag y kag2) |
| `5knkbk3mojgc50o4nq5jcsspab.epk` | `衛宮邸・夜マップ-30.ks` (kag y kag2) |
| `5l28b0m187svrpn8ki207vnsgk.epk` | `街編・3日目-09.ks` (kag y kag2) |
| `5miuj0ehhtjl2bi6tgqv03im68.epk` | `花札-normalバゼットED.ks` (kag y kag2) |
| `5n5dp54stb58s0ab5c3b4t8lv4.epk` | `衛宮邸・夜マップ-18.ks` (kag y kag2) |
| `5o4tci0s1o1pmih8j941acjgsq.epk` | `真・冒頭-02.ks` (kag y kag2) |
| `5ok2l6cmm3e8m5fcvvjs7eg8cn.epk` | `おみくじ運勢009.ks` (kag y kag2) |
| `5pb92l7q7o1fvqdrhscbn1vjpr.epk` | `衛宮邸・4日目-08.ks` (kag y kag2) |
| `5qdkttij0lgcku05kdr266e7hi.epk` | `街・特別編-14.ks` (kag y kag2) |
| `5r4l16kc2i5bb010cgbq5op93v.epk` | `柳洞寺・4日目-18.ks` (kag y kag2) |
| `5rji9r85i7h7a26qad1l01ivbi.epk` | `夜編1-16.ks` (kag y kag2) |
| `5shakt1t337hc613b35mi9uvhq.epk` | `zero花札-normal-時臣6.ks` (kag y kag2) |
| `5t0ah2uius8ss481i5oq055u3q.epk` | `絵馬034.ks` (kag y kag2) |
| `5uj9plba38rpg579vns9161k0c.epk` | `zero花札-normal-ウェイバー1.ks` (kag y kag2) |
| `5utqt3p6hku5m76u3lc9aioqpq.epk` | `zero花札-normal-切嗣6.ks` (kag y kag2) |
| `5v22ein6m4nc3urvri6ib0vpt3.epk` | `衛宮邸・夜マップ-04.ks` (kag y kag2) |
| `5v5klel950jk49s6apht47obs4.epk` | `絵馬033.ks` (kag y kag2) |
| `5v9jo8dvb8340ketunpquom8pj.epk` | `花札-normal士郎3.ks` (kag y kag2) |
| `5vn5hpk2v1debdqmkvo0dgvmo8.epk` | `街編・3日目-22.ks` (kag y kag2) |
| `60iqf5thrhu1obf9s77nadt951.epk` | `夜編2-17.ks` (kag) |
| `61b8ou485rlnfu7p7mr0qjae49.epk` | `zero花札-normal-龍之介6.ks` (kag y kag2) |
| `62lrg06lge70sjk64fld535qb7.epk` | `zero花札-normal-extra3.ks` (kag y kag2) |
| `62nnps5r1tnu7lmjuq0ct2v1dl.epk` | `街編・3日目-11.ks` (kag y kag2) |
| `63nnqhr9l8mp6m9jk0rli737p4.epk` | `夜編1-08.ks` (kag y kag2) |
| `649bj1bdphs5f160f9f4gnq654.epk` | `衛宮邸・3日目-06.ks` (kag y kag2) |
| `66k36b21jkfr5hu3bduaumf49r.epk` | `花札-normal臓硯6.ks` (kag y kag2) |
| `67ukb7lmhr8mvvtetd4im0aa1p.epk` | `夜編2-20.ks` (kag) |
| `682nso6hvlvkirj7pvp44hcig0.epk` | `真・冒頭-11.ks` (kag y kag2) |
| `68ama1a7d76hdajdpce3ku0h88.epk` | `zero花札-normal-切嗣6win.ks` (kag y kag2) |
| `68ja7a83atqtuaos0kh3p1jfit.epk` | `花札-normal臓硯1.ks` (kag y kag2) |
| `68sgtc4n266472e4oc6q6i1f42.epk` | `街編・3日目-16.ks` (kag y kag2) |
| `69kb1povrihranvc34rpo054ea.epk` | `絵馬005.ks` (kag y kag2) |
| `6a72153bq2g0bfgim3dnq1u4jb.epk` | `衛宮邸・3日目-04.ks` (kag y kag2) |
| `6btbc9sf1pi7fmd5qebvr9ggf8.epk` | `ランサー港-04.ks` (kag y kag2) |
| `6c1an84l3tltgi77ksboi76ld2.epk` | `衛宮邸・夜マップ-20.ks` (kag y kag2) |
| `6ckcfb6n5mnvnkff7s6obbnglt.epk` | `おみくじ運勢001.ks` (kag y kag2) |
| `6dqcshrvriv9p4pnbjr3bfjes0.epk` | `衛宮邸・1日目-02.ks` (kag y kag2) |
| `6e2ta8b06a2bo6o2ovulrtdf7v.epk` | `合宿編-11.ks` (kag) |
| `6ercrteteva099p309han8opnq.epk` | `zero花札-normal-ケイネス6win.ks` (kag y kag2) |
| `6hi5du72j2me871mcailcke6v4.epk` | `学校・4日目-26.ks` (kag y kag2) |
| `6i9r0kf89d8l2ubpddnhni01j9.epk` | `花札-story1after.ks` (kag y kag2) |
| `6iknp19pdgi16dcv7uk9i6sk23.epk` | `街編・3日目-19.ks` (kag) |
| `6ipol7dlcdjg4k19tv90hejtba.epk` | `衛宮邸・夜マップ-11.ks` (kag y kag2) |
| `6iquraajscmahj0csqc0op9ebf.epk` | `絵馬039.ks` (kag y kag2) |
| `6ki04e3j14a1llprjatdc9sqm6.epk` | `衛宮邸・3日目-22.ks` (kag y kag2) |
| `6kvaqm68cp0525uv8jv928csg5.epk` | `柳洞寺・2日目-20.ks` (kag y kag2) |
| `6ljqauv19mc5ugu9rkagrebhv8.epk` | `衛宮邸・4日目-20.ks` (kag) |
| `6m4v71sn3ank620lr3m5qkro58.epk` | `衛宮邸・3日目-07.ks` (kag y kag2) |
| `6o260q36btpoa1j9r35i0j1tab.epk` | `衛宮邸・1日目-18.ks` (kag y kag2) |
| `6o847t26icespmqajj6dbrb7vb.epk` | `街編・2日目-17.ks` (kag y kag2) |
| `6p8vogp2hpbq8qhs1p122jq51e.epk` | `街・特別編-07.ks` (kag y kag2) |
| `6p9gi36787erhfsjs0t9gpfmvk.epk` | `zero花札-normal-切嗣3win.ks` (kag y kag2) |
| `6qer0smvmcjlggn0jge9totlt6.epk` | `花札-normal言峰6.ks` (kag y kag2) |
| `6qsqunnke4pj339cq93kurfgmu.epk` | `街編・4日目-16.ks` (kag y kag2) |
| `6r0q81g7iev406nkismipk9pja.epk` | `花札-normal慎二ED.ks` (kag y kag2) |
| `6rnc3s9795hu96gvbccolqkurt.epk` | `夜編2-05.ks` (kag) |
| `6shr98doje71in3s6j5u8enp4m.epk` | `街編・3日目-08.ks` (kag) |
| `6sqkmetn30125a6i1hjpt638g9.epk` | `zero花札-normal-protoED.ks` (kag y kag2) |
| `6t57snk9vmo0d2bdtb51nglcj2.epk` | `魔境編-18.ks` (kag y kag2) |
| `6tcr5ar0qce4keq8dob7cfsctg.epk` | `学校・1日目-02.ks` (kag y kag2) |
| `6u496g03egmvrtenek91tjbqsg.epk` | `zero花札-normal-ウェイバー6win.ks` (kag y kag2) |
| `6v8aj7vfhop9e9nev9mpm6vsoc.epk` | `夜編1-15.ks` (kag y kag2) |
| `705o4gfd22h853sesebarpoksc.epk` | `おみくじ運勢015.ks` (kag y kag2) |
| `7061kh64p9uubi9a8r1gc60t5a.epk` | `zero花札-normal-プリヤチーム3.ks` (kag y kag2) |
| `70mmrb5bemedn6e4c5s6ai472g.epk` | `カレン-05.ks` (kag y kag2) |
| `70p79ab9uvnvm0kvmji13e02jg.epk` | `街編・1日目-19.ks` (kag y kag2) |
| `70vf9j985ueph9i6ibo1c38b9t.epk` | `街・特別編-08.ks` (kag y kag2) |
| `714kqh8h9h8imbbajse9fedkrr.epk` | `魔境編-04.ks` (kag y kag2) |
| `71l2gsndklaujft2ina4sjtj13.epk` | `花札-story6.ks` (kag y kag2) |
| `727t6ki35rcja0cvt0v2csen1q.epk` | `衛宮邸・1日目-08.ks` (kag y kag2) |
| `727ttqav3hv7on0ra2vvnc7ocr.epk` | `学校・1日目-09.ks` (kag) |
| `72ikhr3m8p1koftlk4v1de4f5e.epk` | `zero花札-normal-雁夜3win.ks` (kag y kag2) |
| `72isnb7vpt1kco04r749lo7ce4.epk` | `学校・3日目-11.ks` (kag y kag2) |
| `73so2eondt6dqdi0kr848aeppi.epk` | `街・特別編-04.ks` (kag y kag2) |
| `748p1tmj8ehl3slidp7tcak138.epk` | `花札-normalカレン6.ks` (kag y kag2) |
| `74d8b4d600l83llv251rsk63lr.epk` | `zero花札-normal-龍之介ED.ks` (kag y kag2) |
| `74dt5n077j2p1ngmckdcu7a1ca.epk` | `街編・4日目-07.ks` (kag y kag2) |
| `74ka9p8jraqds59k98apkki4ik.epk` | `花札-normal士郎1.ks` (kag y kag2) |
| `74kbr6fa4otl7affv2fvo0sc1h.epk` | `衛宮邸・2日目-16.ks` (kag y kag2) |
| `750queh8djtvpna9fkpr6c7sel.epk` | `学校・4日目-01.ks` (kag y kag2) |
| `767dbvfkfmuufalqaeg043hfpj.epk` | `魔境編-22.ks` (kag) |
| `767dtsnnsfhodfh1mva1p28nck.epk` | `夜編2-00.ks` (kag) |
| `76dmmv6l41aq3c6abvfupc7a9s.epk` | `魔境編-01.ks` (kag y kag2) |
| `76fcc1sljmamgh9vprvtpl0i39.epk` | `絵馬016.ks` (kag y kag2) |
| `770rqi63auilm2sg3c3gi5plli.epk` | `絵馬001.ks` (kag y kag2) |
| `78es6vnupgh78akjqcvtr91mhi.epk` | `魔境編-21.ks` (kag) |
| `78evcnri4hip13dt6voic7ga4m.epk` | `花札-normal葛木6.ks` (kag y kag2) |
| `790rm4f54fc2n19uf8k6acjc3o.epk` | `花札-normal凛6.ks` (kag y kag2) |
| `797pbsfj6lembo2bfr6s3mpie9.epk` | `絵馬008.ks` (kag y kag2) |
| `798gosfhfufpje6s3m6bt1sv2u.epk` | `花札-normalメイド1.ks` (kag y kag2) |
| `79ilqjvm3cm13g0f9ijrnfmi0p.epk` | `夜編1-14.ks` (kag y kag2) |
| `79m3373l7slppa6g0bba7ac0b7.epk` | `街編・2日目-07.ks` (kag) |
| `79v7oj9eavgha1p3udoaltlpj8.epk` | `夜編1-17.ks` (kag) |
| `7a7ubjf8t3e9nt898t0c56gj5p.epk` | `zero花札-normal-雁夜ED.ks` (kag y kag2) |
| `7acs0i2c3fepkf2ggrb2fkeuho.epk` | `真・冒頭-10.ks` (kag y kag2) |
| `7boisehm98uumj8v7ngpr2jeb2.epk` | `魔境編-32.ks` (kag) |
| `7dfidmghql6gpgtajk04enjjja.epk` | `花札-normal桜ED.ks` (kag y kag2) |
| `7dgh6jdjmuq222q0n432v151q4.epk` | `花札-normal臓硯ED.ks` (kag y kag2) |
| `7e5rilojuoufp7b95fhr8v2tm9.epk` | `夜編1-04.ks` (kag) |
| `7e6eh6svvas31mee01k5tcu5sb.epk` | `街編・1日目-24.ks` (kag y kag2) |
| `7f7b1r5kdgtumg5m0lkdk6iij1.epk` | `絵馬006.ks` (kag y kag2) |
| `7f83bgn1djjvq58osl96bdtdoi.epk` | `衛宮邸・4日目-15.ks` (kag y kag2) |
| `7gab2u3cjhe0lr2bkorp2423ho.epk` | `花札-normal凛3.ks` (kag y kag2) |
| `7gih4bshg078fqg1cckt8262f6.epk` | `裏マップ-12.ks` (kag y kag2) |
| `7gkgs5kqu1v4jq5dt4p7a38unt.epk` | `衛宮邸・夜マップ-26.ks` (kag) |
| `7gkooopgqdb6tian7t2hdktl2j.epk` | `街編・3日目-45.ks` (kag y kag2) |
| `7h818nu9873p10v5rg6vpehve7.epk` | `花札-normal凛1.ks` (kag y kag2) |
| `7hatv8k9002qpitmd6j8rqb576.epk` | `zero花札-normal-ウェイバー3win.ks` (kag y kag2) |
| `7huj0fgrsa3fam4d0ol4ppdqqp.epk` | `花札チュートリアル(前).ks` (kag y kag2) |
| `7i1svjagd53p521mbd8ba51mkl.epk` | `衛宮邸・3日目-19.ks` (kag y kag2) |
| `7j3vk9c717il8ia6mchs57d27a.epk` | `zero花札-normal-ケイネス1.ks` (kag y kag2) |
| `7jc530n36eitj8hdpp2kcalgjj.epk` | `衛宮邸・3日目-08.ks` (kag y kag2) |
| `7k5m32c7b89ckniuqsjr8cofec.epk` | `衛宮邸・夜マップ-08.ks` (kag y kag2) |
| `7kjtfv6kt0ub20rt1odvahpe5r.epk` | `衛宮邸・夜マップ-05.ks` (kag y kag2) |
| `7l9neaesbal4641cse0t7r1svn.epk` | `花札チュートリアル(後).ks` (kag y kag2) |
| `7m7no3800iflhcf25av476o451.epk` | `学校・2日目-23.ks` (kag) |
| `7mjv2n66dcai8jngaf502euimn.epk` | `花札-normal慎二6.ks` (kag y kag2) |
| `7n0fcromg8i3k79dg0vrrrg0pp.epk` | `花札-storyED2.ks` (kag y kag2) |
| `7nf9lcgj6e0f7v3nocca1qsbs0.epk` | `zero花札-normal-時臣6win.ks` (kag y kag2) |
| `7ogt46tbheo24jfnhnmc8d15c1.epk` | `花札-normalイリヤED.ks` (kag y kag2) |
| `7oj6ctcjgt1087s8iarfmmintk.epk` | `衛宮邸・1日目-16.ks` (kag y kag2) |
| `7oj7e43vjesa13o8rhc69c2gk6.epk` | `衛宮邸・3日目-15.ks` (kag y kag2) |
| `7pr4v345n3au28nouqh11p5vo6.epk` | `花札-normal慎二3.ks` (kag y kag2) |
| `7q9tf4etse68htlh5vllmhr0t4.epk` | `魔境編-23.ks` (kag) |
| `7s4aq5n6vdkirehkptacdputud.epk` | `絵馬022.ks` (kag y kag2) |
| `7t0pqsj5resakap392kiokli71.epk` | `絵馬031.ks` (kag y kag2) |
| `7t23j5rrt5n1ghk4r6eor8uu2m.epk` | `学校・1日目-49.ks` (kag) |
| `7t2b75v8kk89ehi3lhgkafl0vq.epk` | `衛宮邸・夜マップ-10.ks` (kag y kag2) |
| `7tcpv74tlui21c13drpm34j2k1.epk` | `学校・1日目-16.ks` (kag) |
| `7tf3b122d61mv6bdnrct1vnfad.epk` | `絵馬028.ks` (kag y kag2) |
| `7tv4jcqdcngs3e99eoqkijtm9p.epk` | `真・冒頭-04.ks` (kag y kag2) |
| `7usbmuigq3hsoq7drjunn61sc8.epk` | `zero花札-normal-時臣3b.ks` (kag y kag2) |
| `bgm_data.epk` | Sin vínculo en el original |
| `flaglist_data.epk` | Sin vínculo en el original |
| `ir_item.epk` | Sin vínculo en el original |
| `ir_quiz.epk` | Sin vínculo en el original |
| `popup_data.epk` | Sin vínculo en el original |
| `quiz_oni.epk` | Sin vínculo en el original |
| `statictext.epk` | Sin vínculo en el original |
| `uistring.epk` | Sin vínculo en el original |

## Cierre y conservación

- Se retiraron por completo las dos carpetas `Temporales` y la copia de trabajo de los insumos de restauración. Se revisaron las rutas físicas y se comprobó la ausencia de uniones o enlaces de directorio antes del borrado.
- Archivos eliminados: 8,484. Tamaño lógico: 20,200,833,761 bytes. Las copias de compilación se regeneran usando los comandos de este manual.
- Se recompilaron ambos EXE desde los insumos conservados. Se cotejaron los ocho recursos del español y el contenido del preparador incrustado en la restauración. Los dos EXE publicados se verificaron antes y después del borrado. En ambos árboles de recursos en crudo coincidieron la lista de archivos, sus tamaños y sus fechas de modificación.

## Verificación de la separación

- Se recompiló en su propia carpeta, sin archivos de la otra compilación y sin instalar una copia del juego. El EXE publicado conservó su huella SHA-256. La prueba del motor de restauración comprobó aplicación, reparación y retirada con archivos de prueba y respaldos intactos. Se retiraron los temporales de esta verificación.
