#!/usr/bin/env python3
"""Aplica uma matriz 2x2 a uma imagem PGM P2."""

import argparse
import math
import sys
from pathlib import Path


class MatrizSingular(ValueError):
    """A matriz não tem inversa (o determinante é quase zero)."""


def ler_pgm(caminho):
    """Lê um PGM P2 e devolve largura, altura, máximo e os pixels em linhas."""
    with Path(caminho).open("rb") as arquivo:
        # Tudo depois de # na linha é comentário, então corto antes de separar.
        tokens = [
            token
            for linha in arquivo
            for token in linha.partition(b"#")[0].split()
        ]

    if len(tokens) < 4 or tokens[0] != b"P2":
        raise ValueError("o arquivo precisa estar no formato PGM P2")
    try:
        largura, altura, maximo = map(int, tokens[1:4])
        amostras = [int(token) for token in tokens[4:]]
    except ValueError as erro:
        raise ValueError("o PGM contém um valor que não é inteiro") from erro
    if largura <= 0 or altura <= 0:
        raise ValueError("largura ou altura inválida no PGM")
    if maximo != 255:
        raise ValueError("o valor máximo do PGM deve ser 255")
    if len(amostras) != largura * altura:
        raise ValueError("a quantidade de pixels não bate com as dimensões do PGM")
    if any(not 0 <= p <= maximo for p in amostras):
        raise ValueError("há pixel fora da faixa definida no cabeçalho do PGM")

    pixels = [amostras[i:i + largura] for i in range(0, len(amostras), largura)]
    return largura, altura, maximo, pixels


def gravar_pgm(caminho, largura, altura, maximo, pixels):
    """Grava um PGM P2 em texto, uma linha do arquivo por linha da imagem."""
    with Path(caminho).open("w", encoding="ascii", newline="\n") as arquivo:
        arquivo.write(f"P2\n{largura} {altura}\n{maximo}\n")
        for linha in pixels:
            arquivo.write(" ".join(map(str, linha)) + "\n")


def determinante(matriz):
    a, b, c, d = matriz
    return a * d - b * c


def produto(a, b):
    """Devolve A vezes B. Em vetor-coluna, B age primeiro e A depois.

    O programa principal não chama essa função: a composição foi testada
    rodando o programa duas vezes e comparando com uma única vez usando
    a matriz produto. Deixei ela aqui porque foi com ela que conferi
    os produtos HR e RH do relatório.
    """
    a11, a12, a21, a22 = a
    b11, b12, b21, b22 = b
    return (
        a11 * b11 + a12 * b21,
        a11 * b12 + a12 * b22,
        a21 * b11 + a22 * b21,
        a21 * b12 + a22 * b22,
    )


def inversa(matriz):
    a, b, c, d = matriz
    det = determinante(matriz)
    if abs(det) < 1e-9:
        raise MatrizSingular("SINGULAR")
    if not math.isfinite(det):
        raise ValueError("o determinante excede a faixa numérica")
    return d / det, -b / det, -c / det, a / det


def arredondar(coordenada):
    """Vizinho mais próximo. No empate (.5), vai para o inteiro maior."""
    return math.floor(coordenada + 0.5)


def transformar(imagem, matriz):
    """Transforma a imagem usando a inversa da matriz.

    A ideia é andar pela imagem de saída, não pela de entrada: para cada
    posição de saída p, calculo q = M^-1 p e copio o pixel de q. Se eu
    andasse pela entrada, alguns pixels de saída ficariam sem ninguém
    para preencher (buracos), porque M pode mandar dois pixels de entrada
    para o mesmo lugar, ou para posições que não são inteiras.
    """
    if not all(math.isfinite(coef) for coef in matriz):
        raise ValueError("os coeficientes da matriz precisam ser finitos")
    a, b, c, d = inversa(matriz)
    largura, altura, maximo, origem = imagem
    cx = (largura - 1) / 2
    cy = (altura - 1) / 2

    destino = []
    for linha in range(altura):
        # Linha 0 é o topo da imagem, mas em y matemático ela é a maior.
        y = cy - linha
        pixels_linha = []
        for coluna in range(largura):
            x = coluna - cx
            u = a * x + b * y
            v = c * x + d * y
            coluna_origem = arredondar(u + cx)
            linha_origem = arredondar(cy - v)
            if 0 <= coluna_origem < largura and 0 <= linha_origem < altura:
                pixels_linha.append(origem[linha_origem][coluna_origem])
            else:
                # Caiu fora do quadro: fundo preto.
                pixels_linha.append(0)
        destino.append(pixels_linha)

    return largura, altura, maximo, destino


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Aplica a matriz [[a11,a12],[a21,a22]] a uma imagem PGM P2."
    )
    parser.add_argument("entrada", help="arquivo PGM de entrada")
    parser.add_argument("saida", help="arquivo PGM de saída")
    for nome in ("a11", "a12", "a21", "a22"):
        parser.add_argument(nome, type=float, help="coeficiente da matriz")
    argumentos = sys.argv[1:] if argv is None else argv
    if argumentos in (["-h"], ["--help"]):
        parser.print_help()
        return 0
    # O "--" é para o argparse não confundir um número negativo
    # (tipo -9e-10) com uma opção de linha de comando.
    args = parser.parse_args(["--", *argumentos])
    try:
        imagem = ler_pgm(args.entrada)
        resultado = transformar(imagem, (args.a11, args.a12, args.a21, args.a22))
        gravar_pgm(args.saida, *resultado)
    except MatrizSingular:
        print("SINGULAR")
        return 2
    except (OSError, ValueError, OverflowError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
