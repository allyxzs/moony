<div align="center">
  <img src="assets/moony-logo.svg" width="100" alt="Logo do Moony, uma lua crescente em céu noturno">
  <h1>Moony</h1>
  <p><strong>Um pequeno observatório para as suas noites.</strong><br>Calendário lunar, próximos marcos e um caderno para guardar o que você viu.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-9e8be0?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/Tkinter-desktop-7f91bb?style=for-the-badge" alt="Aplicativo desktop Tkinter">
    <img src="https://img.shields.io/badge/dados-locais-f4ca7a?style=for-the-badge" alt="Dados locais">
    <img src="https://img.shields.io/badge/licença-MIT-91c5b5?style=for-the-badge" alt="Licença MIT">
  </p>
</div>

<p align="center"><img src="assets/moony-preview.png" alt="Prévia ilustrada do calendário lunar e diário do Moony" width="100%"></p>

## Olhe para cima. Guarde o momento.

O **Moony** acompanha as fases da Lua e dá espaço para registrar pequenas observações do céu. Veja a fase do dia, a parcela iluminada, a idade lunar aproximada e os próximos quartos e luas novas/cheias. Um calendário mensal deixa o ciclo visível de relance.

<p align="center"><img src="assets/moony-demo.gif" alt="Demonstração do calendário e das fases lunares do Moony" width="92%"></p>

## Um observatório pessoal

| Recurso | O que você encontra |
| --- | --- |
| Fase e iluminação | Nome da fase, percentual iluminado e idade lunar estimada para a data selecionada. |
| Calendário mensal | Um pequeno disco lunar em cada dia; selecione datas passadas ou futuras. |
| Próximos marcos | Estimativas dos próximos quartos, Lua Cheia e Lua Nova em UTC. |
| Caderno de observação | Registre o que viu e como estava o céu; remova uma nota com duplo clique. |
| Armazenamento local | O diário é salvo em SQLite no seu dispositivo, sem conta ou sincronização. |

## Abrindo o Moony

Requer **Python 3.10 ou superior** e Tkinter. O restante usa apenas a biblioteca padrão:

```bash
python main.py
```

No Linux, instale `python3-tk` se o Tkinter não estiver incluído na sua instalação do Python. No Windows, você pode iniciar com `run.bat`; no macOS e Linux, use `./run.sh`.

## Como a fase é estimada

O Moony compara a data selecionada a uma Lua Nova de referência e usa o mês sinódico médio de **29,530588853 dias** para estimar a posição no ciclo. A iluminação é aproximada por:

$$I = \frac{1-\cos(2\pi p)}{2}$$

em que \(p\) é a fração transcorrida do ciclo. A Lua real não segue um período perfeitamente constante; os horários são aproximações astronômicas e podem diferir de efemérides de alta precisão.

## Feito por

Criado por [@allyxzs](https://github.com/allyxzs). O Moony mantém a atmosfera ilustrada e acolhedora da família Sunny, com sua própria identidade lunar.

<div align="center"><sub>☾ Que a próxima noite traga uma boa observação.</sub></div>
