from dash import Dash, html, dcc, Input, Output, State, callback_context, ALL
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import networkx as nx
import pandas as pd
from datetime import datetime
import random

from graphe import propager_epidemie
from start import starter

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            .stat-box {
                padding: 1rem;
                border-radius: 0.5rem;
                background-color: #f5f5f5;
                text-align: center;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                margin: 10px;
            }
            .stat-header {
                font-size: 1.2rem;
                font-weight: 600;
                margin-bottom: 0.5rem;
            }
            .stat-value {
                font-size: 2rem;
                font-weight: 700;
            }
            .stat-S { color: #737576; }
            .stat-Inc { color: #FF9800; }
            .stat-Inf { color: #F44336; }
            .stat-R { color: #4CAF50; }
            .stat-V { color: #3F51B5; }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

app.layout = dbc.Container([
    dcc.Store(id='simulation-state', data={
        'initialized': False,
        'running': False,
        'day': 0,
        'population_data': None,
        'graph_data': None,
        'positions': None,
        'history': [],
        'r0_values': [],
        'epidemic_phases': [],
        'total_vaccinated': 0
    }),

    dcc.Interval(
        id='animation-interval',
        interval=500,
        n_intervals=0,
        disabled=True
    ),

    dbc.Row([
        dbc.Col([
            html.H1("Simulateur Interactif d'Epidemie",
                    className="text-center text-primary mb-4")
        ])
    ]),

    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H4("Parametres de la Simulation")),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Button("Demarrer", id='start-btn', color="success", className="w-100 mb-2")
                            ], width=6),
                            dbc.Col([
                                dbc.Button("Pause", id='pause-btn', color="warning", className="w-100 mb-2")
                            ], width=6),
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dbc.Button("(Re)Charger", id='reset-btn', color="danger", className="w-100 mb-2")
                            ], width=6),
                        ]),
                    ], className="mb-3"),

                    html.Hr(),

                    html.H5("Layout de visualisation"),
                    dcc.Dropdown(
                        id='layout-select',
                        options=[
                            {'label': 'Aucun', 'value': 'none'},
                            {'label': 'Fruchterman-Reingold', 'value': 'fruchterman'},
                            {'label': 'Kamada-Kawai', 'value': 'kamada'},
                            {'label': 'Spectral', 'value': 'spectral'},
                            {'label': 'Spring', 'value': 'spring'}
                        ],
                        value='none',
                        className="mb-3"
                    ),

                    html.Hr(),

                    html.H5("Population"),
                    html.Label("Taille de la population"),
                    dcc.Slider(id='n-population', min=50, max=1000, value=500, step=10,
                               marks={50: '50', 500: '500', 1000: '1000'}),

                    html.Label("Nombre de voisins par personne", className="mt-3"),
                    dcc.Slider(id='k-voisins', min=1, max=5, value=3, step=1,
                               marks={i: str(i) for i in range(1, 6)}),

                    html.Label("Distance maximale entre voisins", className="mt-3"),
                    dcc.Slider(id='max-dist', min=0.04, max=0.2, value=0.09, step=0.01,
                               marks={0.04: '0.04', 0.1: '0.1', 0.2: '0.2'}),

                    html.Hr(),

                    html.H5("Parametres de l'infection"),
                    html.Label("Probabilite d'infection"),
                    dcc.Slider(id='proba-infection', min=0.1, max=1.0, value=0.25, step=0.01,
                               marks={0.1: '0.1', 0.5: '0.5', 1.0: '1.0'}),

                    html.Label("Jours d'incubation (min-max)", className="mt-3"),
                    dcc.RangeSlider(id='jour-inc', min=1, max=10, value=[2, 3], step=1,
                                    marks={i: str(i) for i in range(1, 11)}),

                    html.Label("Jours d'infection (min-max)", className="mt-3"),
                    dcc.RangeSlider(id='jour-inf', min=1, max=20, value=[7, 10], step=1,
                                    marks={1: '1', 10: '10', 20: '20'}),

                    html.Hr(),

                    html.H5("Patient Zero"),
                    dcc.Dropdown(
                        id='patient-zero-strategy',
                        options=[
                            {'label': 'Aleatoire', 'value': 'aleatoire'},
                            {'label': 'Central', 'value': 'central'},
                            {'label': 'Cluster', 'value': 'cluster'}
                        ],
                        value='aleatoire',
                        className="mb-3"
                    ),

                    html.Hr(),

                    html.H5("Strategie de Vaccination"),
                    dcc.Dropdown(
                        id='vaccination-strategy',
                        options=[
                            {'label': 'Aucune', 'value': 'aucune'},
                            {'label': 'Aleatoire', 'value': 'aleatoire'},
                            {'label': 'Ciblee (hubs)', 'value': 'ciblee'},
                            {'label': 'Cluster', 'value': 'cluster'}
                        ],
                        value='aucune',
                        className="mb-3"
                    ),

                    html.Label("Pourcentage de vaccination"),
                    dcc.Slider(id='vaccination-percentage', min=0, max=100, value=0, step=1,
                               marks={0: '0%', 50: '50%', 100: '100%'}),

                    html.Hr(),

                    html.H5("Vitesse de Simulation"),
                    dcc.Dropdown(
                        id='simulation-speed',
                        options=[
                            {'label': 'Tres lente', 'value': 1500},
                            {'label': 'Lente', 'value': 1000},
                            {'label': 'Moyenne', 'value': 500},
                            {'label': 'Rapide', 'value': 100},
                            {'label': 'Tres rapide', 'value': 10}
                        ],
                        value=500,
                        className="mb-3"
                    ),

                    html.Hr(),

                    dbc.Button("Telecharger CSV", id='download-btn', color="primary", className="w-100"),
                    dcc.Download(id="download-csv"),
                ])
            ])
        ], width=3),

        dbc.Col([
            dbc.Tabs([
                dbc.Tab([
                    html.Div([
                        html.H3("Reseau de propagation", className="mt-3"),
                        dcc.Graph(id='network-graph', style={'height': '700px'}),

                        html.H3("Statistiques actuelles", className="mt-4"),
                        html.Div(id='stats-display', className="mb-4"),

                        html.Div(id='info-display', className="mb-3"),

                        html.H3("Courbe epidemique", className="mt-4"),
                        dcc.Graph(id='epidemic-curve'),
                    ])
                ], label="Simulation"),

                dbc.Tab([
                    html.Div([
                        html.H3("Analyses avancees", className="mt-3"),
                        dcc.Graph(id='r0-graph'),
                        dcc.Graph(id='phases-graph'),

                        dbc.Row([
                            dbc.Col([
                                dcc.Graph(id='bar-chart')
                            ], width=6),
                            dbc.Col([
                                dcc.Graph(id='bubble-chart')
                            ], width=6),
                        ]),

                        html.H3("Analyse du reseau", className="mt-4"),
                        html.Div(id='network-metrics'),
                        dcc.Graph(id='degree-distribution'),
                    ])
                ], label="Analyses"),

                dbc.Tab([
                    html.Div([
                        html.H3("Donnees de simulation", className="mt-3"),
                        html.Div(id='data-table'),
                        html.Div(id='summary-stats', className="mt-4"),
                    ])
                ], label="Donnees"),
            ])
        ], width=9)
    ])
], fluid=True)


@app.callback(
    [Output('animation-interval', 'disabled'),
     Output('animation-interval', 'interval')],
    [Input('start-btn', 'n_clicks'),
     Input('pause-btn', 'n_clicks'),
     Input('simulation-speed', 'value')],
    [State('simulation-state', 'data')],
    prevent_initial_call=True
)
def control_animation(start_clicks, pause_clicks, speed, state):
    ctx = callback_context
    if not ctx.triggered:
        return True, speed

    button_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if button_id == 'start-btn':
        return False, speed
    elif button_id == 'pause-btn':
        return True, speed
    elif button_id == 'simulation-speed':
        return state.get('running', False) == False, speed

    return True, speed


@app.callback(
    Output('simulation-state', 'data', allow_duplicate=True),
    [Input('reset-btn', 'n_clicks')],
    [State('n-population', 'value'),
     State('k-voisins', 'value'),
     State('max-dist', 'value'),
     State('layout-select', 'value'),
     State('patient-zero-strategy', 'value'),
     State('vaccination-strategy', 'value'),
     State('vaccination-percentage', 'value')],
    prevent_initial_call=True
)
def initialize_simulation(reset_clicks, n_pop, k_voisins, max_dist,
                          layout, patient_zero, vaccination, vacc_pct):
    ctx = callback_context
    if not ctx.triggered:
        return {}

    G, population, pos = starter(n_pop, k_voisins, max_dist)

    if layout == 'kamada':
        pos = nx.kamada_kawai_layout(G, weight=200)
    elif layout == 'fruchterman':
        pos = nx.fruchterman_reingold_layout(G)
    elif layout == 'spectral':
        pos = nx.spectral_layout(G)
    elif layout == 'spring':
        pos = nx.spring_layout(G)

    for p in population:
        p.set_etat('S')

    if patient_zero == 'aleatoire':
        patient_zero_person = population[random.randint(0, len(population) - 1)]
        patient_zero_person.set_etat('Inc')
    elif patient_zero == 'central':
        centrality = nx.degree_centrality(G)
        central_node = max(centrality, key=centrality.get)
        population[central_node].set_etat('Inc')
    elif patient_zero == 'cluster':
        community = nx.community.greedy_modularity_communities(G)
        largest_community = max(community, key=len)
        n = random.choice(list(largest_community))
        population[n].set_etat('Inc')

    total_vaccinated = 0
    if vaccination != 'aucune' and vacc_pct > 0:
        num_to_vaccinate = int(n_pop * vacc_pct / 100)

        if vaccination == 'aleatoire':
            candidates = [p for p in population if p.get_etat() == 'S']
            random.shuffle(candidates)
            for p in candidates[:num_to_vaccinate]:
                p.set_etat('V')
                total_vaccinated += 1

        elif vaccination == 'ciblee':
            degrees = G.degree()
            sorted_nodes = sorted(degrees, key=lambda x: x[1], reverse=True)
            for node_idx, _ in sorted_nodes[:num_to_vaccinate]:
                if population[node_idx].get_etat() == 'S':
                    population[node_idx].set_etat('V')
                    total_vaccinated += 1

        elif vaccination == 'cluster':
            community = nx.community.greedy_modularity_communities(G)
            sorted_communities = sorted(community, key=len, reverse=True)
            vaccinated = 0
            for comm in sorted_communities:
                for n in comm:
                    if population[n].get_etat() == 'S':
                        population[n].set_etat('V')
                        vaccinated += 1
                        if vaccinated >= num_to_vaccinate:
                            break
                if vaccinated >= num_to_vaccinate:
                    break
            total_vaccinated = vaccinated

    initial_stats = calculate_stats(population)

    population_data = [
        {
            'id': p.get_id(),
            'etat': p.get_etat(),
            'voisins': [v.get_id() for v in p.get_voisins()],
            'jours_incubation': p.get_jours_incubation(),
            'jours_infection': p.get_jours_infection()
        }
        for p in population
    ]

    graph_data = {
        'nodes': list(G.nodes()),
        'edges': list(G.edges())
    }

    positions = {str(k): v for k, v in pos.items()}

    return {
        'initialized': True,
        'running': False,
        'day': 0,
        'population_data': population_data,
        'graph_data': graph_data,
        'positions': positions,
        'history': [{'day': 0, **initial_stats}],
        'r0_values': [0],
        'epidemic_phases': ['Debut'],
        'total_vaccinated': total_vaccinated
    }


def calculate_stats(population):
    etats = {'S': 0, 'Inc': 0, 'Inf': 0, 'R': 0, 'V': 0}
    for p in population:
        etats[p.get_etat()] += 1
    etats['Total'] = sum(etats.values())
    return etats


@app.callback(
    Output('simulation-state', 'data', allow_duplicate=True),
    Input('animation-interval', 'n_intervals'),
    [State('simulation-state', 'data'),
     State('proba-infection', 'value'),
     State('jour-inc', 'value'),
     State('jour-inf', 'value')],
    prevent_initial_call=True
)
def simulation_step(n_intervals, state, proba_inf, jour_inc, jour_inf):
    if not state.get('initialized', False):
        return state

    from Personne import Personne
    population_data = state['population_data']
    population = [Personne(p['id']) for p in population_data]

    for i, p in enumerate(population):
        p.set_etat(population_data[i]['etat'])
        p.set_jours_incubation(population_data[i]['jours_incubation'])
        p.set_jours_infection(population_data[i]['jours_infection'])

    for i, p in enumerate(population):
        for voisin_id in population_data[i]['voisins']:
            p.add_voisin(population[voisin_id])

    stats = calculate_stats(population)
    if stats['Inf'] == 0 and stats['Inc'] == 0:
        state['running'] = False
        return state

    propager_epidemie(
        population,
        proba_inf,
        jour_inc[0], jour_inc[1],
        jour_inf[0], jour_inf[1]
    )

    state['day'] += 1

    new_stats = calculate_stats(population)
    state['history'].append({'day': state['day'], **new_stats})

    r0 = calculate_r0(state['history'])
    state['r0_values'].append(r0)

    phase = detect_epidemic_phase(state['history'])
    state['epidemic_phases'].append(phase)

    state['population_data'] = [
        {
            'id': p.get_id(),
            'etat': p.get_etat(),
            'voisins': [v.get_id() for v in p.get_voisins()],
            'jours_incubation': p.get_jours_incubation(),
            'jours_infection': p.get_jours_infection()
        }
        for p in population
    ]

    return state


def calculate_r0(history):
    if len(history) < 2:
        return 0
    current = history[-1]
    previous = history[-2]
    new_infections = current['Inc'] - previous['Inc'] + (current['Inf'] - previous['Inf'])
    infectious_previous = previous['Inc'] + previous['Inf']
    if infectious_previous == 0:
        return 0
    return max(0, new_infections / infectious_previous)


def detect_epidemic_phase(history):
    if len(history) < 3:
        return "Debut"
    current = history[-1]
    prev = history[-2]
    total_infected_current = current['Inc'] + current['Inf']
    total_infected_prev = prev['Inc'] + prev['Inf']

    if total_infected_current == 0:
        return "Fin"

    if total_infected_prev > 0:
        growth_rate = (total_infected_current - total_infected_prev) / total_infected_prev
    else:
        growth_rate = float('inf') if total_infected_current > 0 else 0

    if growth_rate > 0.1:
        return "Croissance exponentielle"
    elif 0 < growth_rate <= 0.1:
        return "Croissance lineaire"
    elif growth_rate == 0:
        return "Plateau"
    else:
        if total_infected_current > 0:
            return "Decroissance"
        else:
            return "Fin"


@app.callback(
    [Output('network-graph', 'figure'),
     Output('epidemic-curve', 'figure'),
     Output('stats-display', 'children'),
     Output('info-display', 'children')],
    Input('simulation-state', 'data')
)
def update_graphs(state):
    if not state.get('initialized', False):
        empty_fig = go.Figure()
        empty_fig.update_layout(title="Initialisez la simulation")
        return empty_fig, empty_fig, html.Div("Aucune donnee"), html.Div()

    network_fig = create_network_graph(state)
    curve_fig = create_epidemic_curve(state)

    if state['history']:
        current = state['history'][-1]
        stats_html = dbc.Row([
            dbc.Col(html.Div([
                html.Div("Susceptibles", className="stat-header stat-S"),
                html.Div(str(current['S']), className="stat-value stat-S")
            ], className="stat-box"), width=2),
            dbc.Col(html.Div([
                html.Div("Incubation", className="stat-header stat-Inc"),
                html.Div(str(current['Inc']), className="stat-value stat-Inc")
            ], className="stat-box"), width=2),
            dbc.Col(html.Div([
                html.Div("Infectes", className="stat-header stat-Inf"),
                html.Div(str(current['Inf']), className="stat-value stat-Inf")
            ], className="stat-box"), width=2),
            dbc.Col(html.Div([
                html.Div("Retablis", className="stat-header stat-R"),
                html.Div(str(current['R']), className="stat-value stat-R")
            ], className="stat-box"), width=2),
            dbc.Col(html.Div([
                html.Div("Vaccines", className="stat-header stat-V"),
                html.Div(str(current['V']), className="stat-value stat-V")
            ], className="stat-box"), width=2),
        ])
    else:
        stats_html = html.Div("Aucune donnee")

    info_html = html.Div([
        html.P(f"Jour actuel: {state['day']}", className="mb-1"),
        html.P(f"R0 actuel: {state['r0_values'][-1]:.2f}" if state['r0_values'] else "", className="mb-1"),
        html.P(f"Phase actuelle: {state['epidemic_phases'][-1]}" if state['epidemic_phases'] else "", className="mb-1"),
    ])

    return network_fig, curve_fig, stats_html, info_html


def create_network_graph(state):
    graph_data = state['graph_data']
    positions = {int(k): v for k, v in state['positions'].items()}
    population_data = state['population_data']

    edge_x, edge_y = [], []
    for edge in graph_data['edges']:
        x0, y0 = positions[edge[0]]
        x1, y1 = positions[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.5, color='#888'),
        hoverinfo='none',
        mode='lines'
    )

    color_map = {
        'S': 'rgba(115, 117, 118, 0.8)',
        'Inc': 'rgba(255, 152, 0, 0.8)',
        'Inf': 'rgba(244, 67, 54, 0.8)',
        'R': 'rgba(76, 175, 80, 0.8)',
        'V': 'rgba(63, 81, 181, 0.8)'
    }

    node_x, node_y, node_colors, node_texts = [], [], [], []
    for node_data in population_data:
        node_id = node_data['id']
        x, y = positions[node_id]
        node_x.append(x)
        node_y.append(y)
        etat = node_data['etat']
        node_colors.append(color_map[etat])

        if etat == 'Inc':
            node_texts.append(f"ID: {node_id}<br>Etat: Incubation<br>Jours: {node_data['jours_incubation']}")
        elif etat == 'Inf':
            node_texts.append(f"ID: {node_id}<br>Etat: Infecte<br>Jours: {node_data['jours_infection']}")
        else:
            node_texts.append(f"ID: {node_id}<br>Etat: {etat}")

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers',
        hoverinfo='text',
        marker=dict(
            color=node_colors,
            size=7.5,
            line=dict(width=0.5, color='#888')
        ),
        text=node_texts
    )

    fig = go.Figure(data=[edge_trace, node_trace],
                    layout=go.Layout(
                        showlegend=False,
                        hovermode='closest',
                        margin=dict(b=0, l=0, r=0, t=0),
                        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
                    ))

    return fig


def create_epidemic_curve(state):
    if len(state['history']) < 2:
        fig = go.Figure()
        fig.update_layout(title="Pas assez de donnees")
        return fig

    df = pd.DataFrame(state['history'])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['day'], y=df['S'], mode='lines', name='Susceptibles',
                             line=dict(color='rgba(115, 117, 118, 0.8)', width=2)))
    fig.add_trace(go.Scatter(x=df['day'], y=df['Inc'], mode='lines', name='Incubation',
                             line=dict(color='rgba(255, 152, 0, 0.8)', width=2)))
    fig.add_trace(go.Scatter(x=df['day'], y=df['Inf'], mode='lines', name='Infectes',
                             line=dict(color='rgba(244, 67, 54, 0.8)', width=2)))
    fig.add_trace(go.Scatter(x=df['day'], y=df['R'], mode='lines', name='Retablis',
                             line=dict(color='rgba(76, 175, 80, 0.8)', width=2)))
    fig.add_trace(go.Scatter(x=df['day'], y=df['V'], mode='lines', name='Vaccines',
                             line=dict(color='rgba(63, 81, 181, 0.8)', width=2)))

    fig.update_layout(
        title='Courbe epidemique',
        xaxis_title='Jour',
        yaxis_title='Nombre d\'individus',
        hovermode='x unified'
    )

    return fig


@app.callback(
    [Output('r0-graph', 'figure'),
     Output('phases-graph', 'figure'),
     Output('bar-chart', 'figure'),
     Output('bubble-chart', 'figure'),
     Output('network-metrics', 'children'),
     Output('degree-distribution', 'figure')],
    Input('simulation-state', 'data')
)
def update_analysis_graphs(state):
    if not state.get('initialized', False):
        empty_fig = go.Figure()
        empty_fig.update_layout(title="Initialisez la simulation")
        return empty_fig, empty_fig, empty_fig, empty_fig, html.Div(), empty_fig

    r0_fig = create_r0_graph(state)
    phases_fig = create_phases_graph(state)
    bar_fig = create_bar_chart(state)
    bubble_fig = create_bubble_chart(state)
    metrics_html = create_network_metrics(state)
    degree_fig = create_degree_distribution(state)

    return r0_fig, phases_fig, bar_fig, bubble_fig, metrics_html, degree_fig


def create_r0_graph(state):
    if len(state['r0_values']) < 2:
        fig = go.Figure()
        fig.update_layout(title="Pas assez de donnees pour R0")
        return fig

    days = list(range(len(state['r0_values'])))

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=days, y=state['r0_values'],
        mode='lines+markers',
        name='R0',
        line=dict(color='rgba(156, 39, 176, 0.8)', width=2)
    ))

    fig.add_shape(
        type="line",
        x0=0, y0=1,
        x1=max(days), y1=1,
        line=dict(color="rgba(0, 0, 0, 0.5)", width=1, dash="dash")
    )

    fig.update_layout(
        title='Evolution du taux de reproduction (R0)',
        xaxis_title='Jour',
        yaxis_title='R0'
    )

    return fig


def create_phases_graph(state):
    if len(state['epidemic_phases']) < 2:
        fig = go.Figure()
        fig.update_layout(title="Pas assez de donnees pour les phases")
        return fig

    phases_df = pd.DataFrame({
        'day': list(range(len(state['epidemic_phases']))),
        'phase': state['epidemic_phases']
    })

    color_map = {
        'Debut': '#FFC107',
        'Croissance exponentielle': '#F44336',
        'Croissance lineaire': '#FF9800',
        'Plateau': '#9C27B0',
        'Decroissance': '#4CAF50',
        'Fin': '#2196F3'
    }

    fig = px.line(phases_df, x='day', y='phase', color='phase',
                  color_discrete_map=color_map)

    fig.update_layout(
        title='Phases de l\'epidemie',
        xaxis_title='Jour',
        yaxis_title='Phase'
    )

    return fig


def create_bar_chart(state):
    if not state['history']:
        fig = go.Figure()
        fig.update_layout(title="Pas de donnees")
        return fig

    current = state['history'][-1]
    categories = ['Susceptibles', 'Incubation', 'Infectes', 'Retablis', 'Vaccines']
    values = [current['S'], current['Inc'], current['Inf'], current['R'], current['V']]
    colors = ['rgba(115, 117, 118, 0.8)', 'rgba(255, 152, 0, 0.8)',
              'rgba(244, 67, 54, 0.8)', 'rgba(76, 175, 80, 0.8)',
              'rgba(63, 81, 181, 0.8)']

    fig = go.Figure(data=[
        go.Bar(x=categories, y=values, marker_color=colors,
               text=values, textposition='auto')
    ])

    fig.update_layout(
        title='Etat actuel de la population',
        xaxis_title='Categorie',
        yaxis_title='Nombre d\'individus'
    )

    return fig


def create_bubble_chart(state):
    nodes_data = []
    for node_data in state['population_data']:
        degree = len(node_data['voisins'])
        etat = node_data['etat']

        if etat == 'Inc':
            days = node_data['jours_incubation']
        elif etat == 'Inf':
            days = node_data['jours_infection']
        else:
            days = 0

        nodes_data.append({
            'id': node_data['id'],
            'degree': degree,
            'state': etat,
            'days': days
        })

    df = pd.DataFrame(nodes_data)

    color_map = {
        'S': 'rgba(115, 117, 118, 0.8)',
        'Inc': 'rgba(255, 152, 0, 0.8)',
        'Inf': 'rgba(244, 67, 54, 0.8)',
        'R': 'rgba(76, 175, 80, 0.8)',
        'V': 'rgba(63, 81, 181, 0.8)'
    }

    fig = px.scatter(
        df, x='degree', y='days', color='state',
        size='degree', hover_name='id',
        color_discrete_map=color_map,
        size_max=40, opacity=0.7
    )

    fig.update_layout(
        title='Potentiel de propagation par individu',
        xaxis_title='Nombre de connexions',
        yaxis_title='Jours dans l\'etat actuel'
    )

    return fig


def create_network_metrics(state):
    G = nx.Graph()
    G.add_nodes_from(state['graph_data']['nodes'])
    G.add_edges_from(state['graph_data']['edges'])

    avg_degree = sum(dict(G.degree()).values()) / G.number_of_nodes()
    density = nx.density(G)

    try:
        avg_clustering = nx.average_clustering(G)
    except:
        avg_clustering = "N/A"

    return dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Degre moyen"),
                    html.H3(f"{avg_degree:.2f}")
                ])
            ])
        ], width=4),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Densite du reseau"),
                    html.H3(f"{density:.4f}")
                ])
            ])
        ], width=4),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H5("Coefficient de clustering"),
                    html.H3(f"{avg_clustering:.4f}" if avg_clustering != "N/A" else "N/A")
                ])
            ])
        ], width=4),
    ])


def create_degree_distribution(state):
    G = nx.Graph()
    G.add_nodes_from(state['graph_data']['nodes'])
    G.add_edges_from(state['graph_data']['edges'])

    degree_sequence = sorted([d for n, d in G.degree()], reverse=True)
    degrees = pd.DataFrame({'degree': degree_sequence})

    fig = px.histogram(
        degrees, x='degree',
        title='Distribution des degres dans le reseau',
        labels={'degree': 'Degre', 'count': 'Nombre de noeuds'},
        nbins=20
    )

    return fig


@app.callback(
    [Output('data-table', 'children'),
     Output('summary-stats', 'children')],
    Input('simulation-state', 'data')
)
def update_data_tab(state):
    if not state['history']:
        return html.Div("Aucune donnee"), html.Div()

    df = pd.DataFrame(state['history'])

    if len(state['r0_values']) > 0:
        r0_padded = state['r0_values'] + [0] * (len(df) - len(state['r0_values']))
        df['R0'] = r0_padded[:len(df)]

    if len(state['epidemic_phases']) > 0:
        phases_padded = state['epidemic_phases'] + [""] * (len(df) - len(state['epidemic_phases']))
        df['Phase'] = phases_padded[:len(df)]

    table = dbc.Table.from_dataframe(df, striped=True, bordered=True, hover=True)

    summary = {
        "Population totale": df['Total'].iloc[0],
        "Duree de la simulation": f"{df['day'].max()} jours",
        "Pic d'infections": f"{df['Inf'].max()} (jour {df['Inf'].idxmax()})",
        "R0 moyen": f"{df['R0'].mean():.2f}" if 'R0' in df.columns else "N/A",
        "Taux d'attaque": f"{df['R'].iloc[-1] / df['Total'].iloc[0]:.2%}"
    }

    summary_cards = dbc.Row([
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardBody([
                                            html.H6(key),
                                            html.H4(value)
                                        ])
                                    ])
                                ], width=4)
                                for key, value in list(summary.items())[:3]
                            ] + [
                                dbc.Col([
                                    dbc.Card([
                                        dbc.CardBody([
                                            html.H6(key),
                                            html.H4(value)
                                        ])
                                    ])
                                ], width=4)
                                for key, value in list(summary.items())[3:]
                            ])

    return html.Div([table], style={'maxHeight': '400px', 'overflowY': 'scroll'}), summary_cards


@app.callback(
    Output("download-csv", "data"),
    Input("download-btn", "n_clicks"),
    State('simulation-state', 'data'),
    prevent_initial_call=True
)
def download_csv(n_clicks, state):
    if not state['history']:
        return None

    df = pd.DataFrame(state['history'])

    if len(state['r0_values']) > 0:
        r0_padded = state['r0_values'] + [0] * (len(df) - len(state['r0_values']))
        df['R0'] = r0_padded[:len(df)]

    if len(state['epidemic_phases']) > 0:
        phases_padded = state['epidemic_phases'] + [""] * (len(df) - len(state['epidemic_phases']))
        df['Phase'] = phases_padded[:len(df)]

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    return dcc.send_data_frame(df.to_csv, f"epidemic_simulation_{timestamp}.csv", index=False)


if __name__ == '__main__':
    app.run()