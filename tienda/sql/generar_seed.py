"""Genera sql/02_seed.sql con los perfumes de las capturas (precios de lista vigentes en la captura)."""
P = [  # slug, marca, nombre, concentración, ml, precio, stock, notas
("valentino-uomo-intense","Valentino","Born In Roma Uomo Intense","EDP",100,419000,8,"Aromático amaderado. Salida: lavanda. Corazón: salvia. Fondo: vainilla y vetiver."),
("valentino-donna-intense","Valentino","Born In Roma Donna Intense","EDP",100,449000,6,"Oriental floral. Salida: jazmín sambac. Corazón: vainilla bourbon. Fondo: vetiver y notas amaderadas."),
("valentino-donna-edp","Valentino","Born In Roma Donna","EDP",100,429000,10,"Floral amaderado. Salida: grosella negra, pimienta rosa y bergamota. Corazón: jazmín sambac. Fondo: vainilla bourbon, cachemira y guayaco."),
("valentino-vanilla-bliss","Valentino","Born In Roma Hair & Body Mist Vanilla Bliss","Mist",100,89000,15,"Bruma perfumada para cabello y cuerpo con acorde gourmand de vainilla y flores blancas."),
("valentino-uomo-edt","Valentino","Born In Roma Uomo","EDT",100,369000,12,"Amaderado aromático. Salida: notas minerales, jengibre y hoja de violeta. Corazón: salvia. Fondo: vetiver y maderas."),
("valentino-extradose-donna","Valentino","Born In Roma Extradose Donna","EDP",100,459000,4,"Floral gourmand intenso con jazmín, vainilla y fondo amaderado."),
("valentino-purple-melancholia","Valentino","Born In Roma Purple Melancholia Uomo","EDT",100,379000,5,"Edición aromática amaderada de la línea Born In Roma Uomo."),
("valentino-coral-donna","Valentino","Born In Roma Coral Fantasy Donna","EDP",100,439000,7,"Floral afrutado con bergamota, rosa y vainilla."),
("valentino-coral-uomo","Valentino","Born In Roma Coral Fantasy Uomo","EDT",100,379000,7,"Aromático afrutado con manzana, salvia, tabaco y vetiver."),
("ysl-y-edp","Yves Saint Laurent","Y","EDP",100,459000,10,"Aromático fougère. Salida: manzana, jengibre y bergamota. Corazón: salvia, enebro y geranio. Fondo: ámbar, haba tonka, cedro y vetiver."),
("ysl-libre-intense","Yves Saint Laurent","Libre Intense","EDP",90,469000,6,"Oriental lavanda. Salida: lavanda, mandarina y bergamota. Corazón: azahar, jazmín y orquídea. Fondo: vainilla, haba tonka y ámbar."),
("ysl-libre-edp","Yves Saint Laurent","Libre","EDP",90,449000,9,"Floral lavanda. Salida: lavanda, mandarina y grosella negra. Corazón: azahar y jazmín. Fondo: vainilla de Madagascar, almizcle, cedro y ámbar gris."),
("ysl-black-opium","Yves Saint Laurent","Black Opium","EDP",90,459000,11,"Oriental vainilla. Salida: pera, pimienta rosa y azahar. Corazón: café, jazmín y almendra amarga. Fondo: vainilla, pachulí, cachemira y cedro."),
("ysl-mon-paris","Yves Saint Laurent","Mon Paris","EDP",90,459000,8,"Chipre afrutado. Salida: fresa, frambuesa, pera y bergamota. Corazón: peonía, jazmín y azahar. Fondo: pachulí, almizcle blanco y ambroxan."),
("ysl-y-le-parfum","Yves Saint Laurent","Y Le Parfum","Parfum",100,499000,5,"Aromático amaderado. Salida: manzana, jengibre y aldehídos. Corazón: lavanda, geranio y salvia. Fondo: haba tonka, pachulí e incienso."),
("ysl-myslf-le-parfum","Yves Saint Laurent","MYSLF Le Parfum","Parfum",100,479000,6,"Floral amaderado intenso centrado en la flor de azahar, con vainilla y maderas."),
("ysl-myslf-edp","Yves Saint Laurent","MYSLF","EDP",100,439000,10,"Floral amaderado. Salida: bergamota de Calabria. Corazón: flor de azahar. Fondo: pachulí y acorde amaderado ambarado."),
("ysl-myslf-intense","Yves Saint Laurent","MYSLF EDT Intense","EDT",100,409000,6,"Variación aromática de MYSLF con flor de azahar y fondo amaderado."),
("ysl-libre-le-parfum","Yves Saint Laurent","Libre Le Parfum","Parfum",90,489000,5,"Floral especiado. Salida: azafrán, mandarina y jengibre. Corazón: lavanda y azahar. Fondo: vainilla, haba tonka y miel."),
("ysl-myslf-absolu","Yves Saint Laurent","MYSLF L'Absolu","Parfum",100,489000,3,"Lanzamiento. Interpretación más intensa de MYSLF con flor de azahar y maderas."),
("dior-homme-sport","Dior","Dior Homme Sport","EDT",125,222530,9,"Amaderado aromático. Salida: limón, jengibre y pimienta rosa. Corazón: elemí. Fondo: ámbar, cedro y madera de oud."),
("dior-sauvage-edp","Dior","Sauvage","EDP",100,246160,14,"Aromático fougère. Salida: bergamota. Corazón: pimienta de Sichuán, lavanda y nuez moscada. Fondo: ambroxan y vainilla. Recargable."),
("dior-homme-cologne","Dior","Dior Homme","Cologne",125,199355,8,"Cítrico almizclado: bergamota de Calabria, pomelo y almizcle blanco."),
("dior-miss-dior","Dior","Miss Dior","EDP",100,273955,10,"Floral. Salida: lirio de los valles, peonía e iris. Corazón: rosa. Fondo: vainilla y almizcle."),
("dior-sauvage-elixir","Dior","Sauvage Elixir","Parfum",60,565845,4,"Especiado amaderado. Salida: canela, nuez moscada, cardamomo y pomelo. Corazón: lavanda. Fondo: regaliz, sándalo, ámbar y pachulí."),
("dior-hypnotic-poison","Dior","Hypnotic Poison","EDT",100,209365,7,"Oriental vainilla. Salida: coco, ciruela y damasco. Corazón: jazmín, tuberosa y rosa. Fondo: vainilla, almendra, sándalo y almizcle."),
]
def q(s): return "'" + s.replace("'", "''") + "'"
rows = [f"({q(m)},{q(n)},{q(c)},{ml},{q(d + ' Notas de referencia: verificar en Fragrantica.')},'/static/img/productos/{s}.jpg',{p},{st})" for s,m,n,c,ml,p,st,d in P]
open("sql/02_seed.sql","w").write("insert into producto (marca,nombre,concentracion,volumen_ml,descripcion,imagen_url,precio,stock) values\n" + ",\n".join(rows) + "\non conflict do nothing;\n")
print(len(P))
