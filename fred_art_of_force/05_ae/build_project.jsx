/* THE ART OF FORCE - construction du projet After Effects.
   NON TESTÉ : After Effects n'était pas disponible lors de l'écriture.
   Dossier attendu : images/0000.png..., audio/musique.wav, audio/effets.wav,
   voix_45s.wav, logo.jpg. Images en suite continue (rendu avec --pas 1). */
(function () {
    var W = 1080, H = 1920, FPS = 25, DUR = 45;
    var root = Folder.selectDialog("Dossier du projet THE ART OF FORCE");
    if (!root) { return; }
    var SEQ = [["S01_AWAKENING", 0, 7], ["S02_REVELATION", 7, 16],
               ["S03_POWER_OF_DETAIL", 16, 28], ["S04_SIGNATURE", 28, 37],
               ["S05_ICON", 37, 41]];

    app.beginUndoGroup("The Art of Force");
    try {
        var proj = app.project || app.newProject();
        proj.bitsPerChannel = 16;
        var dSrc = proj.items.addFolder("01_SOURCES");
        var dSeq = proj.items.addFolder("02_SEQUENCES");
        var dOut = proj.items.addFolder("03_MASTER");

        function importer(chemin, suite) {
            var f = new File(root.fsName + "/" + chemin);
            if (!f.exists) { throw new Error("Fichier absent : " + chemin); }
            var o = new ImportOptions(f);
            if (suite) { o.sequence = true; o.forceAlphabetical = false; }
            var it = proj.importFile(o);
            it.parentFolder = dSrc;
            if (suite) { it.mainSource.conformFrameRate = FPS; }
            return it;
        }
        function effet(calque, id) {
            var e = calque.property("ADBE Effect Parade").addProperty(id);
            if (!e) { throw new Error("Effet indisponible : " + id); }
            return e;
        }
        function cles(prop, liste) {
            for (var i = 0; i < liste.length; i++) { prop.setValueAtTime(liste[i][0], liste[i][1]); }
            for (var k = 1; k <= prop.numKeys; k++) {
                prop.setInterpolationTypeAtKey(k, KeyframeInterpolationType.BEZIER);
            }
        }

        var img = importer("images/0000.png", true);
        var master = proj.items.addComp("MASTER_45s", W, H, 1, DUR, FPS);
        master.parentFolder = dOut;
        master.bgColor = [0, 0, 0];

        for (var s = 0; s < SEQ.length; s++) {
            var d = SEQ[s][2] - SEQ[s][1];
            var c = proj.items.addComp(SEQ[s][0], W, H, 1, d, FPS);
            c.parentFolder = dSeq;
            var l = c.layers.add(img);
            l.startTime = -SEQ[s][1];
            l.name = "RENDU_BLENDER";
            l.property("ADBE Transform Group").property("ADBE Scale")
                .expression = "s = 100 * thisComp.width / thisLayer.width; [s, s]";
            var m = master.layers.add(c);
            m.startTime = SEQ[s][1];
        }

        // Halo discret puis vignette, sur calque d'effets
        var halo = master.layers.addSolid([1, 1, 1], "HALO_HAUTES_LUMIERES", W, H, 1, 41);
        halo.adjustmentLayer = true;
        var gl = effet(halo, "ADBE Glo2");
        gl.property("ADBE Glo2-0002").setValue(75 * 2.55);   // seuil
        gl.property("ADBE Glo2-0003").setValue(24);          // rayon
        gl.property("ADBE Glo2-0004").setValue(.25);         // intensité

        // Titre final
        var logo = importer("logo.jpg", false);
        var cL = proj.items.addComp("LOGO_BLANC", logo.width, logo.height, 1, DUR, FPS);
        cL.parentFolder = dSeq;
        var blanc = cL.layers.addSolid([.957, .953, .941], "BLANC", logo.width, logo.height, 1);
        var cache = cL.layers.add(logo);           // au-dessus : cache par luminance
        blanc.trackMatteType = TrackMatteType.LUMA_INVERTED;
        cache.enabled = false;
        var lg = master.layers.add(cL);
        lg.name = "LOGO_FRED";
        lg.property("ADBE Transform Group").property("ADBE Position").setValue([W / 2, H * .455]);
        lg.property("ADBE Transform Group").property("ADBE Scale").setValue([125, 125]);
        cles(lg.property("ADBE Transform Group").property("ADBE Opacity"),
             [[41, 0], [41.7, 100], [43.4, 100], [44, 0]]);

        var tx = master.layers.addText("THE ART OF FORCE");
        var doc = tx.property("ADBE Text Properties").property("ADBE Text Document");
        var v = doc.value;
        v.resetCharStyle();
        v.font = "Jost-Light"; v.fontSize = 34; v.tracking = 400;
        v.applyFill = true; v.fillColor = [.84, .72, .525];
        v.justification = ParagraphJustification.CENTER_JUSTIFY;
        doc.setValue(v);
        tx.property("ADBE Transform Group").property("ADBE Position").setValue([W / 2, H * .455 + 170]);
        cles(tx.property("ADBE Transform Group").property("ADBE Opacity"),
             [[41.7, 0], [42.4, 100], [43.4, 100], [44, 0]]);

        // Son : musique et effets baissés sous la voix (expression)
        var voix = master.layers.add(importer("voix_45s.wav", false));
        voix.name = "VOIX";
        var sons = [["audio/musique.wav", 0], ["audio/effets.wav", 2]];
        for (var a = 0; a < sons.length; a++) {
            var la = master.layers.add(importer(sons[a][0], false));
            la.property("ADBE Audio Group").property("ADBE Audio Levels").expression =
                "p = [[2.6,6.5],[10,15.6],[16.7,18.9],[19.6,21.1],[22.6,24.6],[28.5,31.3],[34.5,36.2],[41,43.5]];" +
                "g = 0; for (i = 0; i < p.length; i++) { g = Math.max(g, Math.min(" +
                "linear(time, p[i][0] - .3, p[i][0], 0, 1), linear(time, p[i][1], p[i][1] + .7, 1, 0))); }" +
                "n = " + sons[a][1] + " - 9 * g; [n, n]";
        }
        master.openInViewer();
        alert("Projet construit. Ajoutez MASTER_45s à la file de rendu.");
    } catch (e) {
        alert("Arrêt : " + e.message + " (ligne " + e.line + ")");
    } finally {
        app.endUndoGroup();
    }
}());
