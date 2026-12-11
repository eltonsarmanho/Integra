# Compila o relatório de forma reproduzível. Uso: make | make check | make clean
MAIN := main
OUT  := output
ROOT := ../..
.PHONY: all report check clean generated
all: report
MD2TEX := python3 $(ROOT)/scripts/docs/md_to_latex.py
# Conteúdo derivado das fontes de verdade (OpenAPI e guias Markdown); não editar os .tex gerados.
generated:
	python3 $(ROOT)/scripts/docs/openapi_to_latex.py $(ROOT)/docs/api/openapi.yaml > appendices/B-catalogo-endpoints.tex
	$(MD2TEX) $(ROOT)/docs/api/WHATSAPP_INTEGRATION_CONTRACT.md > generated/whatsapp-contract.tex
	$(MD2TEX) $(ROOT)/docs/api/WHATSAPP_INTEGRATION_QUICKSTART.md --shift 0 > generated/whatsapp-quickstart.tex
	$(MD2TEX) $(ROOT)/docs/technical-design-docs/TDD-001-POSTGRESQL-MIGRATION.md --lines 86:276 --shift -2 > generated/tdd001-modelo.tex
	$(MD2TEX) $(ROOT)/docs/technical-design-docs/TDD-001-POSTGRESQL-MIGRATION.md --lines 484:544 --shift -2 > generated/tdd001-migracao.tex
	$(MD2TEX) $(ROOT)/docs/database/MYSQL_TO_POSTGRESQL_MAPPING.md --wide > generated/mysql-pg-mapping.tex
	$(MD2TEX) $(ROOT)/docs/database/DATA_DICTIONARY.md > generated/data-dictionary.tex
	$(MD2TEX) $(ROOT)/docs/privacy/DATA_INVENTORY.md --shift 0 --wide --figure figures/fluxo-dados > generated/data-inventory.tex
	$(MD2TEX) $(ROOT)/docs/privacy/RETENTION_AND_DELETION.md --shift 0 > generated/retention.tex
	$(MD2TEX) $(ROOT)/docs/privacy/DPIA_RIPD.md --shift 0 --landscape-from 8 > generated/ripd.tex
	$(MD2TEX) $(ROOT)/docs/security/THREAT_MODEL.md --shift 0 --figure figures/fronteiras-confianca > generated/threat-model.tex
	$(MD2TEX) $(ROOT)/docs/security/ACCESS_CONTROL_MATRIX.md --landscape-from 7 > generated/access-matrix.tex
report: generated
	latexmk -r latexmkrc $(MAIN).tex
check: report
	@! grep -E "LaTeX Warning: (Reference|Citation).*undefined|There were undefined" $(OUT)/$(MAIN).log \
	  || (echo "ERRO: referências/citações indefinidas"; exit 1)
	@! grep -E "WARN - " $(OUT)/$(MAIN).blg || (echo "ERRO: avisos do biber"; exit 1)
	@! grep -E "Overfull .hbox .([1-9][0-9]+)\.[0-9]+pt" $(OUT)/$(MAIN).log \
	  || (echo "ERRO: conteúdo passando da margem em mais de 10pt"; exit 1)
	@echo "OK: $(OUT)/$(MAIN).pdf sem referências indefinidas"
clean:
	latexmk -r latexmkrc -C $(MAIN).tex
