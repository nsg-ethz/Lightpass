import os, ast
import plotly.express as px



def load_values(lines):
    result = {}
    for line in lines:
        name, val = line.split("=")
        result[name] = float(val)
    return result


def get_base(path):
    if os.path.isfile(path):
        with open(path, "r") as f:
            result_dict = load_values(f.readlines())
            base_mean = (result_dict["general_flow_size_bytes_mean"] / result_dict["all_mean_fct_ms"])
            base_gp = result_dict["goodput_Gbps"]
            base_99th = result_dict["all_median_fct_ms"]
        return {"mean": base_mean, "gp": base_gp,"99th": base_99th}


def add_data(f, df, x, y, architectures, exp_param, bar=False, special=False):
    tikzcolors = exp_param["tikzcolors"]
    legendorder = exp_param["legendorder"]
    draworder = exp_param["draworder"]
    tikzmarker = exp_param["tikzmarker"]
    extracolors = exp_param["extracolors"]
    extramarker = exp_param["extramarker"]

    if bar:
        architectures = sorted(architectures, key=lambda x : legendorder.index(x))
    else:
        architectures = sorted(architectures, key=lambda x : draworder.index(x))

    j = 0
    for arch in architectures:
        output = df[df["Architecture"] == arch][[x] + [y]]
        if arch not in tikzcolors.keys():
            tikzcolors[arch] = extracolors[j]
            tikzmarker[arch] = extramarker[j]
            j+=1
        if bar:
            f.write(f"\\addplot [{tikzcolors[arch]}, fill={tikzcolors[arch]}] table " + "{ \n \n")
        else:
            f.write(f"\\addplot [{tikzcolors[arch]}, mark={tikzmarker[arch]}, forget plot] table " + "{ \n \n")
        
        if special:
            f.write(output[output["Inter ASIC Oversub."] == "2:1"].to_csv(index=False, sep=" ").replace("\n", "\n\n", 1))
        else:
            f.write(output.to_csv(index=False, sep=" ").replace("\n", "\n\n", 1))
        f.write("};\n")
    return


def add_legend(f, architectures, exp_param, bar=False):
    tikzcolors = exp_param["tikzcolors"]
    legendorder = exp_param["legendorder"]
    tikzmarker = exp_param["tikzmarker"]
    legend_translate = exp_param["legend_translate"]

    architectures = sorted(architectures, key=lambda x : legendorder.index(x))
    for arch in architectures:
        if bar:
            f.write("\\addlegendimage{" + f"{tikzcolors[arch]}, ybar, ybar legend, fill={tikzcolors[arch]}" + "}\n")
        else:
            f.write("\\addlegendimage{" + f"{tikzcolors[arch]}, mark={tikzmarker[arch]}" + "}\n")
    f.write("\\if\\addlegend \n \\legend{" + f"{','.join([legend_translate.get(arch, arch) for arch in architectures])}" + "}\n \\fi \n")
    return


def export_tikz_line(df, architectures, name, exp_param, scenario=None, x=None, category=False, median=False, offset=0, letter=["a", "b"], subfigure=False, invert=False, ticks=True, ymax=None):

    
    with open(f"./fig/data/{name}{'_median' if median else ''}.tikz".replace(" ", "_"), "w") as f:

        f.write("\\begin{tikzpicture}\n")
        f.write("\\pgfplotsset{every axis/.append style={font=\\large, line width=1pt, tick style={line width=0.8pt}}," + f"width={'\\linewidth' if median else '0.52\\linewidth'}" + "}\n")

        for i, y in enumerate(["Mean Throughput [%]", "All 99th FCT [ms]"]):
            subfig = "\\textbf{"+f"({letter[i]})"+"}" if subfigure else ""
    
            if median and i == 1:
                break

            if i == 0:
                f.writelines(["\\begin{axis}[ \n ", f"title={subfig} Mean Throughput ({scenario.split('_')[0]}), {'x dir=reverse,' if invert else ''}",
                             "ylabel style={at={(axis description cs:" + f"{-0.1 if median else -0.2}" + ",.5)}, anchor=south, align=center}, ylabel={\\footnotesize Thrp. [\\%]}, scaled ticks=false, "])
                if category:
                    scenarios = df[x].unique()
                    f.writelines(["symbolic x coords={" + ",".join(scenarios) + "}, xtick=data,"])

                f.writelines(["ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}}, tick pos=left,",
                              "ymin=0,", "axis on top,", "xlabel={" + x.replace('%', '\\%').replace('[us]', '[$\\mu$s]') + "},",  
                              "name=first plot, legend style={at={(" + f"{0.5 if median else 1.1}" ",1.26)}, draw=none, anchor=south}, legend columns=-1, xlabel style={yshift=1mm}] \n"])

            else:
                f.writelines(["\\begin{axis}[ \n ", f"title={subfig} $99^{'{th}'}$ Perc. FCT ({scenario.split('_')[0]}), {'x dir=reverse,' if invert else ''}", 
                              "ylabel style={at={(axis description cs:" + f"{-0.1 if median else -0.15}" + ",.5)}, ", "anchor=south, align=center}, ", "ylabel={\\footnotesize FCT [ms]}, ",
                              "xlabel={" + x.replace("%", "\\%").replace("[us]", "[$\\mu$s]") + "}, ", "scaled ticks=false,", "ytick distance=1," if ticks else "", f"ymax={ymax}," if ymax else ""])
                
                if category:
                    scenarios = df[x].unique()
                    f.writelines(["symbolic x coords={" + ",".join(scenarios) + "}, xtick=data,"])
                    
                f.writelines(["ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}}, tick pos=left,",
                              "ymin=0,", "axis on top,", "at=(first plot.east), anchor=west, xshift=15mm, xlabel style={yshift=1mm}] \n"])
            
            add_data(f, df, x, y, architectures, exp_param)
            
            if i == 0:
                add_legend(f, architectures, exp_param)

            f.writelines(["\\end{axis}\n"])
        f.write("\\end{tikzpicture}\n")
    return


def export_tikz_line_special(df, architectures, name, exp_param, scenario=None, x=None, category=False, letter=["a", "b"]):

    with open(f"./fig/data/{name}.tikz".replace(" ", "_"), "w") as f:

        f.write("\\begin{tikzpicture}\n")
        f.write("\\pgfplotsset{every axis/.append style={font=\\large,line width=1pt,tick style={line width=0.8pt}},height=27mm}\n")

        for i, y in enumerate(["Mean Throughput [%]", "All 99th FCT [ms]"]):
            subfig = "\\textbf{"+f"({letter[i]})"+"}"

            if i == 0:
                f.writelines(["\\begin{axis}[ \n ", f"title={subfig} Mean Throughput ({scenario.split('_')[0]}), ", "ylabel style={at={(axis description cs:1.15,.5)}, anchor=north, align=center},",
                              "scaled ticks=false, width=0.8\\linewidth,"])
                if category:
                    scenarios = df[x].unique()
                    f.writelines(["symbolic x coords={" + ",".join(scenarios) + "}, xtick=data,"])

                f.writelines(["ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}}, xtick pos=left, ytick pos=right,",
                              "ymin=-0.5, xticklabels={}, name=first plot, legend style={at={(0.3,1.3)}, draw=none, anchor=south}, legend columns=-1] \n"])

            else:
                f.writelines(["\\begin{axis}[ \n ", f"title={subfig} $99^{'{th}'}$ Perc. FCT ({scenario.split('_')[0]}), ", "ylabel style={at={(axis description cs:1.15,.5)},"
                                " anchor=north, align=center},", "xlabel={" + x.replace("%", "\\%") + "}, ", "scaled ticks=false, width=0.8\\linewidth,"])
                
                if category:
                    scenarios = df[x].unique()
                    f.writelines(["symbolic x coords={" + ",".join(scenarios) + "}, xtick=data,"])

                f.writelines(["ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}}, xtick pos=left, ymin=-10, ymax=65,"
                              "name=second plot, at=(first plot.south), anchor=north, yshift=-4mm, ytick pos=right, xlabel style={yshift=1mm}]] \n"])

            add_data(f, df, x, y, architectures, exp_param)

            if i == 0:
               add_legend(f, architectures, exp_param)
            f.writelines(["\\end{axis}\n"])

            f.writelines(["\\begin{axis}[ylabel style={at={(axis description cs:-0.75,.5)},anchor=south,align=center}, ", f"ylabel={'{\\footnotesize Thrp. [\\%]}' if i==0 else '{\\footnotesize FCT [ms]}'},",
                          "scaled ticks=false,symbolic x coords={2:1}, xtick=data,", "xticklabels={}," if i == 0 else "",
                          "ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}}, tick pos=left, xmin={[normalized]-0.6}, xmax={[normalized]+0.6},", "ymin=99," if i == 0 else "ymin=-0.4,", "legend style={at={(0.42,1.4)}, ",
                          "draw=none,anchor=south}, legend columns=-1,", f"at=({'first' if i==0 else 'second'} plot.west), ",
                          f"name=plot{'first' if i==0 else 'second'}, ", "anchor=east, width=0.3\\linewidth, xshift=-3mm, xlabel style={yshift=1mm}]"])

            add_data(f, df, x, y, architectures, exp_param, special=True)
            f.writelines(["\\end{axis}\n"])

        f.write("\\node[draw,rectangle,minimum width=1mm, minimum height=2mm] at (0.43,1) (box) {}; \n")
        f.write("\\node[draw,rectangle,minimum width=1mm, minimum height=2mm] at (0.43,-1.36) (box2) {}; \n")
        f.write("\\draw[] (box.south west) -- (plotfirst.south east); \n \\draw[] (box.north west) -- (plotfirst.north east); \n")
        f.write("\\draw[] (box2.south west) -- (plotsecond.south east); \n \\draw[] (box2.north west) -- (plotsecond.north east); \n")

        f.write("\\end{tikzpicture}\n")
    return

def export_tikz_bar(df, architectures, exp_param, x=None, name="shuffle_stride", one=False):
    df.loc[:,x] = df.loc[:,x].replace("ML_Ring","ML")
    scenarios = df[x].unique()


    with open(f"./fig/data/{name}.tikz".replace(" ", "_"), "w") as f:
        f.write("\\begin{tikzpicture}\n")
        f.write(
            "\\pgfplotsset{every axis/.append style={font=\\large,line width=1pt,tick style={line width=0.8pt}}, width=0.53\\linewidth}\n")
        for i, y in enumerate(["Mean Throughput [%]","All 99th FCT [ms]"]):
            if i == 0:
                f.writelines(["\\begin{axis}[ \n ", "title=Mean Throughput, ylabel style={at={(axis description cs:-0.2,.5)},",
                              "anchor=south,align=center},", "ylabel={\\footnotesize Thrp. [\\%]},", " xtick pos=left, ybar,   axis on top, xtick=data, xtick align=inside, scaled ticks=false,"
                              "symbolic x coords={" + ",".join(scenarios) + "}," + "ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}},",
                              "bar width=1.8mm, xmin={[normalized]-0.6}, xmax={[normalized]+1.6}," if one else "bar width=1.2mm, xmin={[normalized]-0.6}, xmax={[normalized]+2.6},", 
                              "ymin=0, name=first plot, legend style={at={(1.1,1.25)}, draw=none, anchor=south}, legend columns=-1] \n"])
            else:
                f.writelines(["\\begin{axis}[ \n ", "title=$99^{th}$ Perc. FCT, ylabel style={at={(axis description cs:-0.15,.5)},",
                              "anchor=south, align=center},", "ylabel={\\footnotesize FCT [ms]}," , " xtick pos=left, ybar, axis on top, xtick=data, xtick align=inside, scaled ticks=false,"
                              "symbolic x coords={" + ",".join(scenarios) + "}," + "ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}},",
                              "bar width=1.8mm,xmin={[normalized]-0.6}, xmax={[normalized]+1.6}," if one else "bar width=1.2mm, xmin={[normalized]-0.6}, xmax={[normalized]+2.6},",
                              " ymin=0, at=(first plot.east), anchor=west, xshift=14mm, xlabel style={yshift=1mm}, ytick distance=1] \n"])

            
            add_data(f, df, x, y, architectures, exp_param, bar=True)
            if i == 0:
                add_legend(f, architectures, exp_param, bar=True)
            f.writelines(["\\end{axis}\n"])
        f.write("\\end{tikzpicture}\n")


def style_plotly(fig, legend, scale, measurement, scenario, width, height):

    fig.update_layout(margin=dict(l=10, r=10, t=40, b=20), showlegend=legend, template="plotly_white")
    fig.update_legends(orientation="h", y=1.6,
                                   font_size=9*scale, title_font_size=9*scale)
    fig.add_annotation(text=measurement.replace("All", ""), y=1.05, x=0, xanchor="left",
                                   yanchor="bottom", xref="paper", yref="paper", showarrow=False)
    fig.add_annotation(text=scenario, y=1.05, x=0.5, xanchor="center",
                        yanchor="bottom", xref="paper", yref="paper", showarrow=False)
    fig.update_yaxes(title=None, rangemode="tozero")
    fig.update_layout(font_size=9*scale, width=width*scale, height=height*scale, legend_title=None)
    
    return fig


def plot_measurements(df_data, experiment, exp_param, scenarios=["Web", "Hadoop"], legend=True):
    colors = exp_param["colors"]
    scale = exp_param["scale"]
    default_height = exp_param["default_height"]
    width = exp_param["width"]

    df_data.replace(to_replace=f"^OCS", value="Lightpass",
                    regex=True, inplace=True)
    df_data.replace(to_replace=f"^Base", value="Ideal",
                    regex=True, inplace=True)
    df_data.replace(to_replace=f"^base:1", value="1:1",
                    regex=True, inplace=True)
    df_data.replace(to_replace=f"^Static_new", value="State-of-the-Art",
                    regex=True, inplace=True)
    df_data.replace(to_replace=f"^Static_oneone",
                    value="Oversubscribed (alt. cab.)", regex=True, inplace=True)
    df_data.replace(to_replace=f"^Static", value="Oversubscribed",
                    regex=True, inplace=True)


    if "Architecture" not in df_data:
        print("No data")
        return
    height = default_height + 60 if legend else default_height
    architectures = df_data["Architecture"].unique()
    architectures = sorted(architectures, key=lambda x : exp_param["legendorder"].index(x), reverse=True)

    symbols = ["circle", "x", "diamond", "star-triangle-up"] + ["circle-open", "triangle-up-open","x","line-ns"]
    for scenario in scenarios:
        for i, measurement in enumerate(["Mean Throughput [%]", "All 99th FCT [ms]"]):

            df = df_data.loc[df_data["Scenario"] == scenario].copy()

            if df.empty:
                print(f"No data for {experiment} {scenario} {measurement}")
                continue

            if experiment in ["Load", "Fail"]:
                fig = px.line(df, x="Load [%]", y=measurement, color="Architecture", color_discrete_sequence=colors,
                              symbol="Architecture", symbol_sequence=symbols, markers=True, category_orders={"Architecture": architectures})
                letters = ["a", "b"] if scenario == "Web" else ["c", "d"]
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Load [%]", letter=letters)

            if experiment in ["Host"]:
                fig = px.line(df, x="Load [%]", y=measurement, color="Architecture", color_discrete_sequence=colors,
                                symbol="Architecture", symbol_sequence=symbols, markers=True,  category_orders={"Architecture": architectures})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Load [%]")
                
            elif experiment in ["Two-Stage Topology","Three-Stage Topology"]:
                fig = px.line(df, x="Oversubscription", y=measurement, color="Architecture", color_discrete_sequence=colors,
                              symbol="Architecture", symbol_sequence=symbols, markers=True,  category_orders={"Architecture": architectures})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Oversubscription", category=True, ticks=False)
                
            elif experiment == "Intra-Rack":
                fig = px.line(df, x="Intra-Rack [%]", y=measurement, color="Architecture", color_discrete_sequence=colors,
                              symbol="Architecture", symbol_sequence=symbols, markers=True, category_orders={"Architecture": architectures})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Intra-Rack [%]")
                
            elif experiment == "Skew":
                letters = ["a", "b"] if scenario == "Web" else ["c", "d"]
                fig = px.line(df, x="Skewness [%]", y=measurement, color="Architecture", color_discrete_sequence=colors,
                              symbol="Architecture", symbol_sequence=symbols, markers=True, category_orders={"Architecture": architectures})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Skewness [%]", letter=letters,ticks=False)

            elif experiment == "ML":
                export_tikz_bar(df, ["Ideal","Lightpass","State-of-the-Art","Oversubscribed","Oversubscribed (alt. cab.)"], exp_param, x="Scenario", name=f"{experiment}_{scenario}",one=True)
                #px.bar(df, x="Scenario").show()
                return

            elif "InterASIC" in experiment:
                df = df[df["Architecture"].isin(["Oversubscribed", "1-Port", "2-Port", "4-Port", "Ideal"])]
                fig = px.line(df, x="Inter ASIC Oversub.", y=measurement, color="Architecture", color_discrete_sequence=colors[0:1] + colors[4:7][::-1] + colors[2:], symbol="Architecture",
                              symbol_sequence=symbols[0:1] + symbols[4:7][::-1] + symbols[2:], markers=True,  category_orders={"Architecture": architectures})
                
                if experiment == "InterASIC BW Bundle":
                    export_tikz_line_special(df, ["Oversubscribed", "1-Port", "2-Port", "4-Port", "Ideal"],
                                            f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Inter ASIC Oversub.", category=True)
                else:
                    export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param,
                                 scenario=scenario, x="Inter ASIC Oversub.", category=True, ticks=False)
                
                
            elif experiment == "Reconfiguration Time":
                fig = px.line(df, x="Reconf. Overhead [%]", y=measurement, color="Architecture", color_discrete_sequence=colors, symbol="Architecture",
                              symbol_sequence=symbols, markers=True, category_orders={"Architecture": architectures})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x="Reconf. Overhead [%]", ticks=True, ymax=1.8)
                
            elif experiment in ["No. ASIC", "Buffer Size [MB]", "Traffic Phase Interval [us]"]:
                fig = px.line(df, x=experiment, y=measurement, color="Architecture", color_discrete_sequence=colors, symbol="Architecture",
                              symbol_sequence=symbols, markers=True, category_orders={"Architecture": architectures})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x=experiment, category= ("No. ASIC" in experiment), offset= 4 if "Inter-ASIC oversub" == experiment else 0)

            elif experiment == "Inter-ASIC oversub":
                fig = px.line(df, x=experiment, y=measurement, color="Architecture", color_discrete_sequence=colors[4:], symbol="Architecture",
                              symbol_sequence=symbols[4:], markers=True, category_orders={"Architecture": ["2-ASIC","4-ASIC","6-ASIC","8-ASIC"]})
                export_tikz_line(df, architectures, f"{experiment}_{scenario}", exp_param, scenario=scenario, x=experiment,invert=True)

            fig = style_plotly(fig, legend, scale, measurement, scenario, width, height)
            fig.update_traces(marker_size=8)
            fig.update_traces(marker_size=11, selector=dict(name="Ideal"))
            fig.show()

            #file_name = f"../fig/{experiment}_{scenario}_{measurement.replace(' [ms]','')}.pdf".replace(" ", "_")
            # fig.write_image(file_name)
    return





# Functions for the prototype

def plot(filename, shift=0, maximum_bw = 400):
    x=[]
    y=[]
    port1 = [132,148,164,180]
    port2 = [140,156,172,188]
    ports = port1 + port2

    with open(filename) as f:
        for i in range(shift):
            y.append(0)
        for line in f.readlines()[1:]:
            bw = ast.literal_eval(",".join(line.split(",")[1:]))
            y.append(sum([bw[port] for port in ports])/(maximum_bw)*100)
        while len(y) < 300:
            y.append(0)

    
    return y



def export_tikz_line_proto(df, architectures, name, colors, legend_translate, x=None, category=False):
    
    with open(f"./fig/data/{name}.tikz".replace(" ","_"),"w") as f:
        f.write("\\usetikzlibrary{spy}\n")
        f.write("\\begin{tikzpicture}")
        f.write("\\pgfplotsset{every axis/.append style={line width=1pt, tick style={line width=0.8pt}}}\n")
        #f.write("\\begin{scope} [spy using outlines={circle, magnification=8, connect spies}] \n")
        for i, y in enumerate(["Inter-ASIC Link Util. [%]"]):
            if i == 0:
                f.writelines(["\\begin{axis}[ \n ", "ylabel style={at={(axis description cs:-0.1,.5)}, anchor=south, align=center}, ylabel={\\footnotesize Inter-ASIC \\\\ Link Util. [\\%]}, width=0.965\\linewidth, height=25mm, xlabel={Time [s]}, scaled ticks=false, "])
                if category:
                    scenarios = df[x].unique()
                    f.writelines(["symbolic x coords={"+ ",".join(scenarios) +"}, xtick=data,"])
                f.writelines(["ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}}, tick pos=left,", 
                              "ymin=0, ymax=105, xmin=0, xmax=3, name=first plot, legend style={at={(0.4,1.35)}, draw=none, anchor=south}, legend columns=-1, xlabel style={yshift=1mm}] \n"])
                              
            for j, architecture in enumerate(architectures):
                output = df[df["Architecture"]==architecture][[x] + [y]]
                f.write(f"\\addplot [{colors[j%len(colors)]}] table " + "{ \n \n")
                f.write(output.to_csv(index=False,sep=" ").replace("\n", "\n\n", 1))
                f.write("};\n")
            if i == 0:
                f.write("\\if\\addlegend \n \\legend{" + f"{",".join([legend_translate.get(arch, arch) for arch in architectures])}" + "}\n \\fi \n")   
            #f.writelines(["\\coordinate (spypoint) at (axis cs:16.3,3); \n", "\\coordinate (magnifyglass) at (axis cs:20,52);\n", "\\coordinate (spypoint1) at (axis cs:12.3,3);\n",
            #             "\\coordinate (spypoint2) at (axis cs:8.3,3);\n", "\\coordinate (spypoint3) at (axis cs:4.3,3);\n"])
            f.writelines(["\\end{axis}\n"])

        """f.writelines(["\\clip (magnifyglass) circle[radius=0.4cm]; \n","\\node[draw,circle,minimum width=4mm] at (magnifyglass) { \n", 
                      "\\begin{axis}[scale=10, xshift=-45.4cm,yshift=-2mm, width=0.9\\linewidth, scaled ticks=false, ymin=0, ymax=105, xmin=0, xmax=22, name=first plot, yticklabels={\\empty},xticklabels={\\empty}] "])
        for j, architecture in enumerate(architectures):
                output = df[df["Architecture"]==architecture][[x] + [y]]
                f.write(f"\\addplot [{colors[j%len(colors)]}] table " + "{ \n \n")
                f.write(output.to_csv(index=False,sep=" ").replace("\n", "\n\n", 1))
                f.write("};\n")
        f.writelines(["\\end{axis}\n"])
        f.write("};\n \\end{scope}\n")
        f.writelines(["\\begin{scope}\n", "\\node[draw=blue,circle, thick, inner sep=0mm, minimum width=8mm] at (magnifyglass) (magnify) {};\n", 
                      "\\node[draw=blue,circle,thick, inner sep=0mm, minimum width=2mm] at (spypoint1) {};\n","\\node[draw=blue,circle,thick, inner sep=0mm, minimum width=2mm] at (spypoint2) {};\n",
                      "\\node[draw=blue,circle,thick, inner sep=0mm, minimum width=2mm] at (spypoint3) {};\n", "\\node[draw=blue,circle, thick, inner sep=0mm, minimum width=2mm] at (spypoint) (point) {}; \n",
                      "\\draw[blue,line width=0.2mm] (magnify) -- (point);\n"])
        f.write("\\end{scope}\n") """
        f.write("\\end{tikzpicture}\n")


def export_tikz_bar_proto(colors, experiments, legend_translate, performance, x=None, name="llm_training", one=False, ):

    scenarios = ["LLM Training"]

    with open(f"./fig/data/{name}.tikz".replace(" ", "_"), "w") as f:
        f.write("\\begin{tikzpicture}\n")
        f.write(
            "\\pgfplotsset{every axis/.append style={font=\\large,line width=1pt,tick style={line width=0.8pt}}, width=0.85\\linewidth}\n")
        f.writelines(["\\begin{axis}[ \n ", "title={}, ylabel style={at={(axis description cs:-0.2,.5)},",
                        "anchor=south,align=center},", "ylabel={\\footnotesize Tokens \\\\ per Second},", " xtick pos=left, ybar=2mm, axis on top, xtick=data, xtick align=inside, scaled ticks=false,"
                        "symbolic x coords={" + ",".join(scenarios) + "},",
                        "bar width=8mm, xmin={[normalized]-0.6}, xmax={[normalized]+0.6},", 
                        "ymin=0, name=first plot, legend style={at={(0.4,1.25)}, draw=none, anchor=south}, legend columns=-1] \n"])

        for i, exp_order in enumerate([1,0,3,2]):   
            f.write(f"\\addplot [{colors[i]}, fill={colors[i]}] table " + "{ \n")
            f.write("Scenario Tokens/second\n")
            f.write(f"{{LLM Training}} {performance[exp_order]}\n")
            f.write("};\n")

        for i, name in enumerate(experiments):
            f.write("\\addlegendimage{" + f"{colors[i]}, ybar, ybar legend, fill={colors[i]}" + "}\n")
        f.write("\\if\\addlegend\n")
        f.write("\\legend{" + f'{",".join([legend_translate[arch] for arch in legend_translate.keys()])}' + "}\n")
        f.write("\\fi\n")
        f.writelines(["\\end{axis}\n"])
        f.write("\\end{tikzpicture}\n")




# Functions for the Algorithm eval


def export_tikz_line_algo(df, ASIC, name, x=None, category=False,log=False, tworows=False, colors = [], marker = ["*","*","*","x","x","x"]):
    with open(f"./fig/data/{name}.tikz".replace(" ","_"),"w") as f:
        f.write("\\begin{tikzpicture}\n")
        f.write("\\pgfplotsset{every axis/.append style={font=\\large,line width=1pt,tick style={line width=0.8pt}},height=25mm}\n")
        
        y = "Time [us]"
        
        f.writelines(["\\begin{axis}[ \n ","title=,ylabel style={at={(axis description cs:-0.12,.5)},anchor=south,align=center}, tick pos=left, ylabel={\\footnotesize Runtime [$\\mu$s]}, xlabel={\\# Packet Switch Ports}, scaled ticks=false,"])
        if category:
            scenarios = df[x].unique()
            f.writelines(["symbolic x coords={"+ ",".join(scenarios) +"}, xtick=data,"])
        f.writelines(["ticklabel style={/pgf/number format/fixed,/pgf/number format/.cd, 1000 sep = {}},", 
                        f"{'ymode=log,' if log else 'ymin=-100, ymax=1100,'}" + "axis on top, name=first plot, legend style={at={(0.45,1.1)},draw=none,anchor=south},legend columns=-1, xlabel style={yshift=1mm}",
                        ',legend columns=2,transpose legend' if tworows else '', "] \n"])                 
        for j, architecture in enumerate(ASIC):
            output = df[df["#ASIC"]==architecture][[x] + [y]]
            f.write(f"\\addplot [{colors[j%len(colors)]},mark={marker[j%len(marker)]}] table " + "{ \n \n")
            f.write(output.to_csv(index=False,sep=" ").replace("\n", "\n\n", 1))
            f.write("};\n")     
        f.write("\\legend{" + f"{",".join(ASIC)}" + "}\n")    
        f.writelines(["\\end{axis}\n"])
        f.write("\\end{tikzpicture}\n")


