from shiny import App, render, ui, reactive
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# Configuração da UI
app_ui = ui.page_fluid(
    ui.panel_title("Análise Estatística"),
    
    ui.layout_sidebar(
        ui.sidebar(
            ui.h3("Configurações de Dados"),
            # Seleção do arquivo
            ui.input_file("file", "Escolha o arquivo CSV:", accept=[".csv"]),
            
            ui.input_select("var_x", "Variável Quantitativa (X / Principal):", choices=[]),
            ui.input_select("var_y", "Variável Resposta (Y - para Regressão):", choices=[]),
            
            ui.hr(),
            ui.h3("Parâmetros do Teste de Hipóteses"),
            # 2.a) Variância populacional
            ui.input_numeric("sigma2", "Variância Populacional (σ²):", value=1.0, min=0.0001),
            # 2.b) Tipo de teste
            ui.input_radio_buttons(
                "test_type", "Tipo de Teste:",
                {"bilateral": "Bilateral", "direita": "Unilateral à Direita", "esquerda": "Unilateral à Esquerda"}
            ),
            #  Valor de mu0
            ui.input_slider("mu0", "Valor de de μ₀:", min=0.0, max=100.0, value=0.0, step=0.1),
            #  Nível de significância
            ui.input_slider("alpha", "Nível de Significância (α):", min=0.01, max=0.15, value=0.05, step=0.01),
            
            ui.hr(),
            ui.h3("Intervalo de Confiança"),
            # Nível de confiança
            ui.input_slider("conf_level", "Nível de Confiança (1 - α):", min=0.80, max=0.99, value=0.95, step=0.01)
        ),
        
        ui.navset_card_tab(
            # TAB1: Análise Descritiva
            ui.nav_panel(
                "Análise Descritiva",
                ui.layout_column_wrap(
                    ui.value_box("Tamanho da Amostra (n)", ui.output_text("stat_n")),
                    ui.value_box("Média", ui.output_text("stat_mean")),
                    ui.value_box("Desvio-Padrão", ui.output_text("stat_sd")),
                    width=1/3
                ),
                ui.layout_column_wrap(
                    ui.value_box("Mediana", ui.output_text("stat_median")),
                    ui.value_box("Mínimo", ui.output_text("stat_min")),
                    ui.value_box("Máximo", ui.output_text("stat_max")),
                    width=1/3
                ),
                ui.hr(),
                ui.layout_column_wrap(
                    ui.output_plot("plot_hist"),
                    ui.output_plot("plot_boxplot"),
                    width=1/2
                )
            ),
            
            # TAB2: Inferência (Teste de Hipóteses e IC)
            ui.nav_panel(
                "Inferência Estatística",
                ui.h3("Teste de Hipóteses (Variância Conhecida)"),
                ui.output_table("table_hypothesis"),
                ui.hr(),
                ui.h3("Intervalo de Confiança Normal para a Média"),
                ui.output_table("table_ci")
            ),
            
            # TAB3: Regressão Linear
            ui.nav_panel(
                "Regressão Linear Simples",
                ui.layout_column_wrap(
                    ui.value_box("Coeficiente de Correlação (R)", ui.output_text("reg_r")),
                    ui.value_box("Determinação (R²)", ui.output_text("reg_r2")),
                    ui.value_box("Equação da Reta", ui.output_text("reg_equation")),
                    width=1/3
                ),
                ui.hr(),
                ui.output_plot("plot_scatter")
            )
        )
    )
)

# Server
def server(input, output, session):
    
    # ler o arquivo de dados
    @reactive.calc
    def data():
        file_info = input.file()
        if file_info is None:
            return None
        # Tratamento de dados  pandas
        df = pd.read_csv(file_info[0]["datapath"])
        return df

    # 1. atualizar as opções dos selects "APENAS" quando o arquivo mudar (Evita o loop que resetava o input_select)
    @reactive.effect
    @reactive.event(data)
    def update_dropdowns():
        df = data()
        if df is not None:
            num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            ui.update_select("var_x", choices=num_cols, selected=num_cols[0] if num_cols else None)
            ui.update_select("var_y", choices=num_cols, selected=num_cols[1] if len(num_cols) > 1 else None)

    # 2. Atualizar o slider do mu0 isoladamente quando a variável X for alterada
    @reactive.effect
    def update_mu0_slider():
        df = data()
        if df is not None:
            num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if num_cols:
                col_selected = input.var_x() if input.var_x() else num_cols[0]
                
                # Previne erros caso a interface ainda esteja sincronizando com as colunas novas
                if col_selected in df.columns:
                    col_min = float(df[col_selected].min())
                    col_max = float(df[col_selected].max())
                    col_mean = float(df[col_selected].mean())
                    
                    # Se os valores forem quase idênticos ou inválidos, define um padrão seguro
                    if np.isnan(col_min) or np.isnan(col_max) or col_min == col_max:
                        ui.update_slider("mu0", min=-90.0, max=180.0, value=0.0, step=0.1)
                    else:
                        # Cria uma folga de 10% para os lados de forma controlada
                        folga = abs(col_max - col_min) * 0.1 if col_max != col_min else 1.0
                        ui.update_slider(
                            "mu0", 
                            min=round(col_min - folga, 2), 
                            max=round(col_max + folga, 2), 
                            value=round(col_mean, 2),
                            step=0.01 if abs(col_max - col_min) < 5 else 0.1
                        )

    # --- ESTATÍSTICAS DESCRITIVAS ---
    @output
    @render.text
    def stat_n():
        df = data()
        return str(len(df[input.var_x()].dropna())) if df is not None and input.var_x() else "-"

    @output
    @render.text
    def stat_mean():
        df = data()
        return f"{df[input.var_x()].mean():.4f}" if df is not None and input.var_x() else "-"

    @output
    @render.text
    def stat_sd():
        df = data()
        return f"{df[input.var_x()].std():.4f}" if df is not None and input.var_x() else "-"

    @output
    @render.text
    def stat_median():
        df = data()
        return f"{df[input.var_x()].median():.4f}" if df is not None and input.var_x() else "-"

    @output
    @render.text
    def stat_min():
        df = data()
        return f"{df[input.var_x()].min():.4f}" if df is not None and input.var_x() else "-"

    @output
    @render.text
    def stat_max():
        df = data()
        return f"{df[input.var_x()].max():.4f}" if df is not None and input.var_x() else "-"

    # Histograma
    @output
    @render.plot
    def plot_hist():
        df = data()
        if df is None or not input.var_x():
            return None
        fig, ax = plt.subplots()
        sns.histplot(df[input.var_x()].dropna(), kde=True, ax=ax, color="skyblue")
        ax.set_title(f"Histograma de {input.var_x()}")
        return fig

    # Boxplot
    @output
    @render.plot
    def plot_boxplot():
        df = data()
        if df is None or not input.var_x():
            return None
        fig, ax = plt.subplots()
        sns.boxplot(y=df[input.var_x()].dropna(), ax=ax, color="lightgreen")
        ax.set_title(f"Boxplot de {input.var_x()}")
        return fig

    # ---  TESTE DE HIPÓTESES (Variância Conhecida) ---
    @output
    @render.table
    def table_hypothesis():
        df = data()
        if df is None or not input.var_x() or input.mu0() is None:
            return pd.DataFrame({"Aviso": ["Aguardando parâmetros válidos..."]})
        
        x = df[input.var_x()].dropna()
        n = len(x)
        x_bar = x.mean()
        
        sigma = np.sqrt(input.sigma2())
        mu0 = input.mu0()
        alpha = input.alpha()
        
        # Estatística de Teste Z
        z_stat = (x_bar - mu0) / (sigma / np.sqrt(n))
        
        # Cálculo do P-valor e Decisão
        if input.test_type() == "bilateral":
            p_val = 2 * (1 - stats.norm.cdf(abs(z_stat)))
            crit_z = stats.norm.ppf(1 - alpha/2)
            rejeita = abs(z_stat) > crit_z
        elif input.test_type() == "direita":
            p_val = 1 - stats.norm.cdf(z_stat)
            crit_z = stats.norm.ppf(1 - alpha)
            rejeita = z_stat > crit_z
        else: # esquerda
            p_val = stats.norm.cdf(z_stat)
            crit_z = stats.norm.ppf(alpha)
            rejeita = z_stat < crit_z
            
        decisao = "Rejeita H₀" if rejeita else "Não rejeita H₀"
        
        res_df = pd.DataFrame({
            "Parâmetro": ["Média Amostral", "Z Estatística", "P-Valor", "Nível α", "Decisão"],
            "Valor": [f"{x_bar:.4f}", f"{z_stat:.4f}", f"{p_val:.4f}", f"{alpha}", decisao]
        })
        return res_df

    # --- INTERVALO DE CONFIANÇA NORMAL ---
    @output
    @render.table
    def table_ci():
        df = data()
        if df is None or not input.var_x():
            return pd.DataFrame({"Aviso": ["Aguardando upload de dados..."]})
            
        x = df[input.var_x()].dropna()
        n = len(x)
        x_bar = x.mean()
        sigma = np.sqrt(input.sigma2()) # Utilizando a mesma variância conhecida informada
        conf = input.conf_level()
        
        z_crit = stats.norm.ppf(1 - (1 - conf) / 2)
        margin_error = z_crit * (sigma / np.sqrt(n))
        
        li = x_bar - margin_error
        ls = x_bar + margin_error
        
        return pd.DataFrame({
            "Métrica": ["Nível de Confiança", "Limite Inferior (LI)", "Limite Superior (LS)"],
            "Valor": [f"{conf*100:.1f}%", f"{li:.4f}", f"{ls:.4f}"]
        })

    # --- REGRESSÃO LINEAR SIMPLES ---
    @reactive.calc
    def regression_calc():
        df = data()
        if df is None or not input.var_x() or not input.var_y():
            return None
        # Se o usuário escolher a mesma variável para X e Y, evita dar erro
        if input.var_x() == input.var_y():
            return None
            
        sub_df = df[[input.var_x(), input.var_y()]].dropna()
        x = sub_df[input.var_x()]
        y = sub_df[input.var_y()]
        
        # Faz o cálculo da regressão linear
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        return {"slope": slope, "intercept": intercept, "r": r_value, "r2": r_value**2, "x": x, "y": y}

    @output
    @render.text
    def reg_r():
        res = regression_calc()
        return f"{res['r']:.4f}" if res else "-"

    @output
    @render.text
    def reg_r2():
        res = regression_calc()
        return f"{res['r2']:.4f}" if res else "-"

    @output
    @render.text
    def reg_equation():
        res = regression_calc()
        if res:
            sign = "+" if res['intercept'] >= 0 else "-"
            return f"Y = {res['slope']:.4f}*X {sign} {abs(res['intercept']):.4f}"
        return "-"

    @output
    @render.plot
    def plot_scatter():
        res = regression_calc()
        if res is None:
            return None
            
        fig, ax = plt.subplots()
        ax.scatter(res['x'], res['y'], alpha=0.6, color="purple", label="Dados Observados")
        
        # Desenha a linha de regressão ajustada
        x_vals = np.array([res['x'].min(), res['x'].max()])
        y_vals = res['intercept'] + res['slope'] * x_vals
        ax.plot(x_vals, y_vals, color="red", linewidth=2, label="Reta de Regressão")
        
        ax.set_xlabel(input.var_x())
        ax.set_ylabel(input.var_y())
        ax.set_title("Dispersão e Linha de Regressão")
        ax.legend()
        return fig
    
app = App(app_ui, server)
