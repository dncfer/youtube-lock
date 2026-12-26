SHELL := /bin/bash
VIDEO ?= aqz-KE-bpKQ

.PHONY: help setup doctor doctor-kiosk run kiosk reset check test

help:
	@echo "youtube-lock"
	@echo ""
	@echo "Uso:"
	@echo "  make setup        Instala dependencias del sistema (Ubuntu/Debian)"
	@echo "  make doctor       Verifica que el modo escritorio esté listo"
	@echo "  make doctor-kiosk Verifica que el modo kiosco esté listo"
	@echo "  make run [VIDEO=URL_o_ID]  Ejecuta en la sesión gráfica actual"
	@echo "  make kiosk [VIDEO=URL_o_ID]  Ejecuta en modo kiosco (desde TTY)"
	@echo "  make reset        Borra la contraseña guardada"
	@echo "  make check        Sintaxis y tests automatizados"
	@echo "  make test         Solo los tests automatizados"

setup:
	@echo "Instalando dependencias del sistema..."
	sudo apt-get update
	sudo apt-get install -y \
		python3 python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 \
		libwebkit2gtk-4.1-0 systemd cage \
		gstreamer1.0-libav gstreamer1.0-plugins-bad
	@chmod +x run.sh guarda.sh kiosk.sh youtube_lock.py doctor.sh
	@echo "Listo. Ejecuta: make doctor"

doctor:
	@bash ./doctor.sh

doctor-kiosk:
	@bash ./doctor.sh --kiosk

test:
	python3 -m unittest discover -s tests -v

check: test
	python3 -m py_compile youtube_lock.py
	bash -n run.sh
	bash -n guarda.sh
	bash -n kiosk.sh
	bash -n doctor.sh
	@echo "check: OK"

run: doctor
	bash ./run.sh "$(VIDEO)"

kiosk: doctor-kiosk
	bash ./kiosk.sh "$(VIDEO)"

reset:
	python3 youtube_lock.py --reset
