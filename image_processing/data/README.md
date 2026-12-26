# Dígitos manuscritos

`optdigits.csv.gz` contiene los 5620 dígitos de *Optical Recognition of Handwritten Digits*, de E. Alpaydin y
C. Kaynak (1998), publicados en el [repositorio de UCI](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits)
con licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).
DOI [10.24432/C50P49](https://doi.org/10.24432/C50P49).

- Las primeras 3823 filas son la parte de entrenamiento, `optdigits.tra`, escrita por 30 personas.
- Las otras 1797 son la parte de prueba, `optdigits.tes`, escrita por 13 personas distintas.
- Cada fila tiene 64 conteos de 0 a 16, por filas, y el dígito. El archivo no identifica a quien escribió.

**Cambios.** Las dos partes se unieron en un archivo comprimido. Los valores y su orden no cambian.

**Origen de la copia.** Las filas se tomaron del paquete `keel-ds` 0.2.5, que reúne las dos partes. La de
prueba coincide fila por fila con la copia de scikit-learn. La de entrenamiento se comprobó por su tamaño y porque no repite ninguna
fila de la prueba. El archivo original de UCI no estaba disponible al preparar la copia.

SHA-256 del texto sin comprimir:
`ff5bdca1a597fde4361854eeec741dc671a97633a1de46f1ac23fc173f95306b`
