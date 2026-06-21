# 1. Cria uma cópia para trabalhar
dados <- dados_originais

# 2. Limpa e converte a coluna Velocidade (remove texto e garante formato numérico)
dados$Velocidade <- gsub(" km/h", "", as.character(dados$Velocidade))
dados$Velocidade <- gsub(",", ".", dados$Velocidade) # Garante o ponto decimal
dados$Velocidade <- as.numeric(dados$Velocidade)

# 3. Separação robusta das Coordenadas
# Remove espaços em branco que possam atrapalhar a separação
dados$Coordenadas <- trimws(as.character(dados$Coordenadas))

# Separa a Latitude (tudo o que está antes da vírgula)
dados$Latitude <- sapply(strsplit(dados$Coordenadas, ","), "[", 1)
dados$Latitude <- as.numeric(trimws(dados$Latitude))

# Separa a Longitude (tudo o que está depois da vírgula)
dados$Longitude <- sapply(strsplit(dados$Coordenadas, ","), "[", 2)
dados$Longitude <- as.numeric(trimws(dados$Longitude))

# 4. Remove a coluna antiga de texto
dados$Coordenadas <- NULL

# 5. Remove APENAS as linhas onde a conversão falhou completamente
dados <- dados[!is.na(dados$Velocidade) & !is.na(dados$Latitude), ]

# 6. Exporta o ficheiro final limpo
write.csv(dados, "dados_limpos_para_o_shiny.csv", row.names = FALSE)