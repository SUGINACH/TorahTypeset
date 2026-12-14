### מאקרו-יסוד: כל הפקודות והסביבות בשימוש בגוף `main/book.tex` (מיון לפי תדירות)

| פקודה/סביבה | בגוף main/book.tex | בגוף 2/book.tex | הוגדרה ב-build.js (main / 2) | סופקה על ידי | ייצוג ראשון ב-RED | הפניות במתאם | הפניות ב-build.js של RED |
|---|---|---|---|---|---|---|---|
| `\tparen` | 1799 | 93 | yes / yes | (builder-defined) | unwrapped to plain text — no smaller-paren span | 1 | 4 |
| `\torahpar` | 1475 | 61 | yes / yes | (builder-defined) | body line; window via engine first-word-mode (windowLines NOT passed) | 0 | 0 |
| `\torahsidemark` | 1327 | 0 | yes / no | (builder-defined) | כותרת 7 - … line (margin-note mode; suppressed under 140 chars since previous note unless manual) | 1 | 0 |
| `\par` | 1090 | 26 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\hspace` | 954 | 15 | no / no | latex.ltx (LaTeX kernel) | no horizontal-space line in RED source (dropped) | 0 | 0 |
| `\vspace` | 569 | 20 | no / no | latex.ltx (LaTeX kernel) | no vertical-space line in RED source (dropped) | 0 | 0 |
| `\textbf` | 554 | 19 | no / no | latex.ltx (LaTeX kernel) | inline font range <TorahBold>…</> (latexToRedLine) | 4 | 8 |
| `\noindent` | 545 | 13 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\dotfill` | 319 | 5 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\pageref` | 319 | 5 | no / no | latex.ltx (LaTeX kernel) | index entries rebuilt from collectSimanFolios (positional) | 1 | 0 |
| `\torahshortpar` | 273 | 14 | yes / yes | (builder-defined) | body line (no window) | 0 | 0 |
| `\torahsubhead` | 223 | 8 | yes / yes | (builder-defined) | כותרת 5 - … line | 0 | 0 |
| `\begin{multicols}` | 139 | 6 | no / no | multicol.sty | engine column flow ('balance-chapter-end'); no explicit block in RED source | 0 | 0 |
| `\torahornament` | 139 | 6 | yes / yes | (builder-defined) | post-layout vector ornament in decorateTorah (no reserved space; skipped when near page bottom) | 1 | 0 |
| `\simanheader` | 138 | 5 | yes / yes | (builder-defined) | כותרת 2 - [שאלה: ]<question> line (buildRedSource) | 1 | 0 |
| `\tocsiman` | 138 | 5 | yes / yes | (builder-defined) | engine TOC generated from headings | 0 | 0 |
| `\nopagebreak` | 42 | 8 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\setHalachaTab` | 37 | 0 | yes / no | (builder-defined) | NOT MAPPED (edgeTabs has no adapter mapping) | 0 | 0 |
| `\label` | 35 | 4 | no / no | latex.ltx (LaTeX kernel) | dropped (anchors are not text) | 1 | 0 |
| `\tochalacha` | 35 | 4 | yes / yes | (builder-defined) | engine TOC generated from headings | 0 | 0 |
| `\torahhalacha` | 35 | 4 | yes / yes | (builder-defined) | כותרת 3 - <halacha> line | 0 | 0 |
| `\fontsize` | 30 | 13 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\selectfont` | 30 | 13 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\centering` | 22 | 4 | no / no | latex.ltx (LaTeX kernel) | dropped (heading modes decide alignment) | 0 | 0 |
| `\\` | 7 | 5 | no / no | TeX primitive (line break) | to be reviewed (Stage 4) | 0 | 0 |
| `\textwidth` | 5 | 0 | no / no | plain TeX parameter (built into the format) | to be reviewed (Stage 4) | 0 | 0 |
| `\clearpage` | 4 | 3 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\rule` | 4 | 0 | no / no | latex.ltx (LaTeX kernel) | NOT MAPPED in adapter | 0 | 0 |
| `\setlength` | 4 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\torahheadingfont` | 4 | 0 | yes / no | (builder-defined) | implicit (font family TorahHead chosen by adapter) | 0 | 0 |
| `\begin{center}` | 3 | 3 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\gdef` | 2 | 2 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\currentHalacha` | 2 | 2 | yes / yes | (builder-defined) | to be reviewed (Stage 4) | 0 | 0 |
| `\thispagestyle` | 2 | 1 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\blacklozenge` | 2 | 0 | no / no | amssymb.sty | to be reviewed (Stage 4) | 0 | 0 |
| `\color` | 2 | 0 | no / no | xcolor.sty | NOT MAPPED in adapter (text colour) | 0 | 0 |
| `\fboxrule` | 2 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\fboxsep` | 2 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\fcolorbox` | 2 | 0 | no / no | xcolor.sty | to be reviewed (Stage 4) | 0 | 0 |
| `\raisebox` | 2 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\headsepdot` | 1 | 1 | yes / yes | (builder-defined) | to be reviewed (Stage 4) | 0 | 0 |
| `\settorahfont` | 1 | 1 | yes / yes | (builder-defined) | to be reviewed (Stage 4) | 0 | 0 |
| `\tocpart` | 1 | 1 | yes / yes | (builder-defined) | engine TOC generated from headings (no TOC lines in RED source) | 0 | 0 |
| `\torahpart` | 1 | 1 | yes / yes | (builder-defined) | כותרת 1 - <part> - <first halacha> line | 0 | 0 |
| `\null` | 1 | 0 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\showpageborderfalse` | 1 | 0 | no / no | (builder-defined newif: showpageborder) | to be reviewed (Stage 4) | 0 | 0 |
| `\showpagebordertrue` | 1 | 0 | no / no | (builder-defined newif: showpageborder) | to be reviewed (Stage 4) | 0 | 0 |
| `\textheight` | 1 | 0 | no / no | plain TeX parameter (built into the format) | to be reviewed (Stage 4) | 0 | 0 |
| `\begin{minipage}` | 1 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |

### מאקרו-יסוד שהוגדרו ב-builder אך אינם בשימוש בשני ספרי ה-book.tex השמורים

| שם | סוג | הוגדר ב-main | הוגד ב-2 | nargs | ראש ההגדרה |
|---|---|---|---|---|---|
| `rm` | babelfont-family | no | yes |  | [branch 2] \\babelfont{rm}[${opts.join(', ')}]{${regFile}}`; } } return `\\babelfont{rm}[Script=Hebrew, Renderer=HarfBuzz, AutoFakeBold=2.2]{${fontName}}`; } // --- קריאת קובץ Word… |
| `torah@fncnt` | count-register | yes | no |  | \newcount\torah@fncnt \newcommand{\torahfn}[1]{% \global\advance\torah@fncnt by 1\relax \nobreak\footnote{\protected@write\@auxout{}{\string\torahfnpage{\the\torah@fncnt… |
| `torah@poscnt` | count-register | yes | no |  | \newcount\torah@poscnt \newcommand{\torahsidemark}[1]{% \global\advance\torah@poscnt by 1\relax \edef\torah@curid{tpos@\the\torah@poscnt}% \savepos \protected@write\@aux… |
| `siman` | counter | yes | yes |  | \newcounter{siman} \newsavebox{\simanmeasurebox} \newcommand{\simanheader}[3]{% \par\refstepcounter{siman}% \label{#1}% \sbox{\simanmeasurebox}{% \begin{minipage}{\textw… |
| `hebrew_gematria` | lua-function (inside directlua/luacode in preamble) | yes | yes |  | function hebrew_gematria(num, gershayim) num = tonumber(num) or 0 if num <= 0 then return tostring(num) end |
| `@makefnmark` | macro | yes | no |  | \\renewcommand{\\@makefnmark}{\\hbox{\\@textsuperscript{\\normalfont(\\@thefnmark)}}}' : ''} \renewcommand{\@makefntext}[1]{% \parindent 0pt% \noindent\fontsize{${fnFont… |
| `@makefntext` | macro | yes | yes | 1 | \renewcommand{\@makefntext}[1]{% \parindent 0pt% \noindent\fontsize{${fnFontPt.toFixed(2)}pt}{${(fnFontPt * 1.28).toFixed(2)}pt}\selectfont \textbf{${fnMarkParens ? '(\\… |
| `bookCopyrightText` | macro | yes | yes |  | \newcommand{\bookCopyrightText}{${config.showCopyrightFooter ? escapeLatex((config.copyrightText \|\| '<מוסתר — טקסט זכויות ברירת המחדל של build.js:82>').trim()) : ''}} ${… |
| `bookPageNoteText` | macro | yes | yes |  | \newcommand{\bookPageNoteText}{${config.showPageNote ? escapeLatex((config.pageNote \|\| '').trim()) : ''}} \newcommand{\bookCopyrightText}{${config.showCopyrightFooter ? … |
| `bookTitleText` | macro | yes | yes |  | \newcommand{\bookTitleText}{${escapeLatex(bookTitle)}} \newcommand{\currentHalacha}{} \newcommand{\headsepdot}{\hspace{0.45em}\raisebox{0.12ex}{\scriptsize$\blacklozenge… |
| `columnseprulecolor` | macro | yes | no |  | \\def\\columnseprulecolor{\\color{black!35}}` : ''} \setlength{\multicolsep}{5pt plus 2pt minus 1pt} ${config.keepQuestionWithAnswer !== false ? '\\premulticols=5\\basel… |
| `currentTabLabel` | macro | yes | no |  | \newcommand{\currentTabLabel}{} \newcommand{\currentTabY}{-120} \newcommand{\setHalachaTab}[2]{\gdef\currentTabY{#1}\gdef\currentTabLabel{#2}} ${(config.edgeTabs && conf… |
| `currentTabY` | macro | yes | no |  | \newcommand{\currentTabY}{-120} \newcommand{\setHalachaTab}[2]{\gdef\currentTabY{#1}\gdef\currentTabLabel{#2}} ${(config.edgeTabs && config.sectionNotesMode !== 'margin'… |
| `footnoterule` | macro | yes | yes |  | \\renewcommand{\\footnoterule}{\\kern-3pt \\centerline{\\rule{${fnRuleFrac}\\textwidth}{0.45pt}} \\kern 4pt}` : `\\renewcommand{\\footnoterule}{\\kern-3pt \\hrule width … |
| `footrulewidth` | macro | yes | yes |  | \renewcommand{\footrulewidth}{0pt} ${footBlocks} ${headBlocks}`; } function buildSimanHeaderMacro() { const simStyle = config.simanHeaderStyle \|\| 'classic'; const qStyle… |
| `headornament` | macro | yes | yes |  | \newcommand{\headornament}{% \hspace{0.55em}% \raisebox{0.15ex}{\scriptsize$\blacklozenge$}% \hspace{0.55em}% } \newcommand{\headrulefill}{\hspace{0.75em}\leaders\hrule … |
| `headrulefill` | macro | yes | yes |  | \newcommand{\headrulefill}{\hspace{0.75em}\leaders\hrule height 0.95pt\hfill\hspace{0.75em}} \newcommand{\bookPageNoteText}{${config.showPageNote ? escapeLatex((config.p… |
| `headrulewidth` | macro | yes | yes |  | \renewcommand{\headrulewidth}{${headRuleW}} \renewcommand{\footrulewidth}{0pt} ${footBlocks} ${headBlocks}`; } function buildSimanHeaderMacro() { const simStyle = config… |
| `hebgem` | macro | yes | yes | 1 | \newcommand{\hebgem}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr#1\relax, false))}} \newcommand{\hebgemg}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr… |
| `hebgemg` | macro | yes | yes | 1 | \newcommand{\hebgemg}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr#1\relax, true))}} \renewcommand{\thepage}{${thePageExpr}} \renewcommand{\thefootnote}{${confi… |
| `string` | macro | yes | no |  | \gdef\string\csname\space\torah@curid\string\endcsname{\noexpand\the\noexpand\lastxpos}}% \hbox dir TLT to 0pt{% \@ifundefined{\torah@curid}{% \kern 0.28cm \raisebox{0pt… |
| `thefootnote` | macro | yes | yes |  | \renewcommand{\thefootnote}{${config.footnoteGershayim ? '\\hebgemg{\\value{footnote}}' : '\\hebgem{\\value{footnote}}'}} \setlength{\columnsep}{${colSep}cm} ${colRulePt… |
| `thepage` | macro | yes | yes |  | \renewcommand{\thepage}{${thePageExpr}} \renewcommand{\thefootnote}{${config.footnoteGershayim ? '\\hebgemg{\\value{footnote}}' : '\\hebgem{\\value{footnote}}'}} \setlen… |
| `tocfront` | macro | yes | no | 2 | \newcommand{\tocfront}[2]{% \par\vspace{0.35em}% \noindent\textbf{\fontsize{11.5pt}{15pt}\selectfont #1}\hspace{0.4em}\dotfill\hspace{0.4em}\textbf{\pageref{#2}}\par } \… |
| `torah@curid` | macro | yes | no |  | \edef\torah@curid{tpos@\the\torah@poscnt}% \savepos \protected@write\@auxout{}{\string\expandafter\string\gdef\string\csname\space\torah@curid\string\endcsname{\noexpand… |
| `torahfn` | macro | yes | no | 1 | \newcommand{\torahfn}[1]{% \global\advance\torah@fncnt by 1\relax \nobreak\footnote{\protected@write\@auxout{}{\string\torahfnpage{\the\torah@fncnt}{\arabic{page}}}#1}% … |
| `torahfnpage` | macro | yes | no | 2 | \newcommand{\torahfnpage}[2]{} \makeatletter \newcount\torah@fncnt \newcommand{\torahfn}[1]{% \global\advance\torah@fncnt by 1\relax \nobreak\footnote{\protected@write\@… |
| `torahfrontmidhead` | macro | yes | no | 1 | \newcommand{\torahfrontmidhead}[1]{% \par\addvspace{0.85em plus 2pt minus 1pt}% {\centering\torahheadingfont\fontsize{${(baseSize * 1.08).toFixed(2)}pt}{${lineSkip}pt}\s… |
| `torahfrontpar` | macro | yes | no | 2 | \newcommand{\torahfrontpar}[2]{% \par\addvspace{0.52em plus 1.5pt minus 1pt}% \begingroup \settorahfont ${centerSkips} \noindent${openerFontExpr}\hspace{0.48em}#2\par \e… |
| `torahfrontsection` | macro | yes | no | 3 | \newcommand{\torahfrontsection}[3]{% \clearpage \phantomsection \label{#2}% \gdef\currentHalacha{#3}% \vspace*{0.35cm}% {\centering\textbf{\torahheadingfont\fontsize{18.… |
| `torahinlinetag` | macro | yes | no | 1 | \newcommand{\torahinlinetag}[1]{% \par\addvspace{0.55em plus 1pt minus 0.5pt}% \noindent{\color{black!68}\vrule width 2.2pt height 1.85ex depth 0.35ex\hspace{0.4em}\font… |
| `torahprosepar` | macro | yes | no | 1 | \newcommand{\torahprosepar}[1]{% \par\addvspace{0.5em plus 2pt minus 1pt}% \begingroup \settorahfont \noindent\hspace*{1em}#1\par \endgroup } \newcommand{\torahfrontpar}… |
| `showpageborder` | newif | yes | no |  | \\newif\\ifshowpageborder\\showpagebordertrue\n'; if (config.pageBorderStyle === 'single' \|\| config.pageBorderStyle === 'double') { const m1 = 20; const w1 = (tabM.paper… |
| `@auxout` | preamble-only-control-sequence | no | no |  |  |
| `@ifundefined` | preamble-only-control-sequence | no | no |  |  |
| `@nameuse` | preamble-only-control-sequence | no | no |  |  |
| `@thefnmark` | preamble-only-control-sequence | no | no |  |  |
| `addvspace` | preamble-only-control-sequence | no | no |  |  |
| `advance` | preamble-only-control-sequence | no | no |  |  |
| `arabic` | preamble-only-control-sequence | no | no |  |  |
| `babelfont` | preamble-only-control-sequence | no | no |  |  |
| `babelprovide` | preamble-only-control-sequence | no | no |  |  |
| `baselineskip` | preamble-only-control-sequence | no | no |  |  |
| `begingroup` | preamble-only-control-sequence | no | no |  |  |
| `bfseries` | preamble-only-control-sequence | no | no |  |  |
| `cdot` | preamble-only-control-sequence | no | no |  |  |
| `clubpenalty` | preamble-only-control-sequence | no | no |  |  |
| `colorbox` | preamble-only-control-sequence | no | no |  |  |
| `columnsep` | preamble-only-control-sequence | no | no |  |  |
| `columnwidth` | preamble-only-control-sequence | no | no |  |  |
| `csname` | preamble-only-control-sequence | no | no |  |  |
| `detokenize` | preamble-only-control-sequence | no | no |  |  |
| `dimen` | preamble-only-control-sequence | no | no |  |  |
| `dimexpr` | preamble-only-control-sequence | no | no |  |  |
| `directlua` | preamble-only-control-sequence | no | no |  |  |
| `displaywidowpenalty` | preamble-only-control-sequence | no | no |  |  |
| `documentclass` | preamble-only-control-sequence | no | no |  |  |
| `dp` | preamble-only-control-sequence | no | no |  |  |
| `edef` | preamble-only-control-sequence | no | no |  |  |
| `else` | preamble-only-control-sequence | no | no |  |  |
| `emergencystretch` | preamble-only-control-sequence | no | no |  |  |
| `empty` | preamble-only-control-sequence | no | no |  |  |
| `endcsname` | preamble-only-control-sequence | no | no |  |  |
| `endgroup` | preamble-only-control-sequence | no | no |  |  |
| `expandafter` | preamble-only-control-sequence | no | no |  |  |
| `fancyfoot` | preamble-only-control-sequence | no | no |  |  |
| `fancyhead` | preamble-only-control-sequence | no | no |  |  |
| `fancyhf` | preamble-only-control-sequence | no | no |  |  |
| `fi` | preamble-only-control-sequence | no | no |  |  |
| `footnote` | preamble-only-control-sequence | no | no |  |  |
| `frenchspacing` | preamble-only-control-sequence | no | no |  |  |
| `global` | preamble-only-control-sequence | no | no |  |  |
| `hangafter` | preamble-only-control-sequence | no | no |  |  |
| `hangindent` | preamble-only-control-sequence | no | no |  |  |
| `hbox` | preamble-only-control-sequence | no | no |  |  |
| `hfill` | preamble-only-control-sequence | no | no |  |  |
| `hrule` | preamble-only-control-sequence | no | no |  |  |
| `hss` | preamble-only-control-sequence | no | no |  |  |
| `ht` | preamble-only-control-sequence | no | no |  |  |
| `hypersetup` | preamble-only-control-sequence | no | no |  |  |
| `if` | preamble-only-control-sequence | no | no |  |  |
| `ifdim` | preamble-only-control-sequence | no | no |  |  |
| `ifnum` | preamble-only-control-sequence | no | no |  |  |
| `ifshowpageborder` | preamble-only-control-sequence | no | no |  |  |
| `ifx` | preamble-only-control-sequence | no | no |  |  |
| `ignorespaces` | preamble-only-control-sequence | no | no |  |  |
| `kern` | preamble-only-control-sequence | no | no |  |  |
| `lastxpos` | preamble-only-control-sequence | no | no |  |  |
| `leaders` | preamble-only-control-sequence | no | no |  |  |
| `leftskip` | preamble-only-control-sequence | no | no |  |  |
| `makeatletter` | preamble-only-control-sequence | no | no |  |  |
| `makeatother` | preamble-only-control-sequence | no | no |  |  |
| `makebox` | preamble-only-control-sequence | no | no |  |  |
| `multicolsep` | preamble-only-control-sequence | no | no |  |  |
| `needspace` | preamble-only-control-sequence | no | no |  |  |
| `newcommand` | preamble-only-control-sequence | no | no |  |  |
| `newcount` | preamble-only-control-sequence | no | no |  |  |
| `newcounter` | preamble-only-control-sequence | no | no |  |  |
| `newif` | preamble-only-control-sequence | no | no |  |  |
| `newsavebox` | preamble-only-control-sequence | no | no |  |  |
| `nobreak` | preamble-only-control-sequence | no | no |  |  |
| `noexpand` | preamble-only-control-sequence | no | no |  |  |
| `numexpr` | preamble-only-control-sequence | no | no |  |  |
| `pagestyle` | preamble-only-control-sequence | no | no |  |  |
| `paperwidth` | preamble-only-control-sequence | no | no |  |  |
| `parbox` | preamble-only-control-sequence | no | no |  |  |
| `pardir` | preamble-only-control-sequence | no | no |  |  |
| `parfillskip` | preamble-only-control-sequence | no | no |  |  |
| `parindent` | preamble-only-control-sequence | no | no |  |  |
| `parskip` | preamble-only-control-sequence | no | no |  |  |
| `phantomsection` | preamble-only-control-sequence | no | no |  |  |
| `premulticols` | preamble-only-control-sequence | no | no |  |  |
| `protected@write` | preamble-only-control-sequence | no | no |  |  |
| `quad` | preamble-only-control-sequence | no | no |  |  |
| `raggedcolumns` | preamble-only-control-sequence | no | no |  |  |
| `raggedleft` | preamble-only-control-sequence | no | no |  |  |
| `raggedright` | preamble-only-control-sequence | no | no |  |  |
| `refstepcounter` | preamble-only-control-sequence | no | no |  |  |
| `relax` | preamble-only-control-sequence | no | no |  |  |
| `renewcommand` | preamble-only-control-sequence | no | no |  |  |
| `rightskip` | preamble-only-control-sequence | no | no |  |  |
| `rotatebox` | preamble-only-control-sequence | no | no |  |  |
| `savepos` | preamble-only-control-sequence | no | no |  |  |
| `sbox` | preamble-only-control-sequence | no | no |  |  |
| `scriptsize` | preamble-only-control-sequence | no | no |  |  |
| `space` | preamble-only-control-sequence | no | no |  |  |
| `textdir` | preamble-only-control-sequence | no | no |  |  |
| `the` | preamble-only-control-sequence | no | no |  |  |
| `tolerance` | preamble-only-control-sequence | no | no |  |  |
| `usebox` | preamble-only-control-sequence | no | no |  |  |
| `usepackage` | preamble-only-control-sequence | no | no |  |  |
| `value` | preamble-only-control-sequence | no | no |  |  |
| `vrule` | preamble-only-control-sequence | no | no |  |  |
| `wd` | preamble-only-control-sequence | no | no |  |  |
| `widowpenalty` | preamble-only-control-sequence | no | no |  |  |
| `chalonbox` | savebox | yes | yes |  | \newsavebox{\chalonbox} \newcommand{\torahpar}[3]{% \par\addvspace{${parGapEm}em plus 0.4pt minus 1pt}% \begingroup \settorahfont \clubpenalty=10000 \sbox{\chalonbox}{${… |
| `simanmeasurebox` | savebox | yes | no |  | \newsavebox{\simanmeasurebox} \newcommand{\simanheader}[3]{% \par\refstepcounter{siman}% \label{#1}% \sbox{\simanmeasurebox}{% \begin{minipage}{\textwidth}% \centering $… |

קובצי TeX שנטענו בהידור הישן ושימשו לסיווג: `babel-ca-hebrew.tex`, `babel.sty`, `babel-hebrew.tex`, `luababel.def`, `nil.ldf`, `bigintcalc.sty`, `bitset.sty`, `gettitlestring.sty`, `iftex.sty`, `ifvtex.sty`, `infwarerr.sty`, `intcalc.sty`, `kvdefinekeys.sty`, `ltxcmds.sty`, `pdfescape.sty`, `pdftexcmds.sty`, `stringenc.sty`, `uniquecounter.sty`, `amsfonts.sty`, `amssymb.sty`, `article.cls`, `fontenc.sty`, `fontmath.ltx`, `latex.ltx`, `epstopdf-base.sty`, `etoolbox.sty`, `fancyhdr.sty`, `fontspec-luatex.sty`, `fontspec.cfg`, `fontspec.sty`, `geometry.sty`, `color.cfg`, `graphics.cfg`, `luatex.def`, `graphics.sty`, `graphicx.sty`, `keyval.sty`, `mathcolor.ltx`, `trig.sty`, `hycolor.sty`, `hluatex.def`, `hyperref.sty`, `pd1enc.def`, `puenc.def`, `kvoptions.sty`, `kvsetkeys.sty`, `l3backend-luatex.def`, `epstopdf-sys.cfg`, `nameref.sty`, `needspace.sty`, `refcount.sty`, `rerunfilecheck.sty`, `multicol.sty`, `url.sty`, `xcolor.sty`, `ctablestack.sty`, `luatexbase.sty`

