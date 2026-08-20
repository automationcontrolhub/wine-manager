import { useEffect } from 'react';

/**
 * Su schermo stretto le tabelle delle dashboard diventano elenchi di card
 * (le regole stanno in index.css, sezione ".mobile-shell"). Nascondendo il
 * <thead> però ogni valore perderebbe il nome della sua colonna: qui si copia
 * il testo di ogni <th> nell'attributo data-label della cella corrispondente,
 * che il CSS mostra poi come etichetta accanto al valore.
 *
 * Lo si fa a runtime invece che scrivendo data-label a mano nel JSX per non
 * dover toccare le ~25 tabelle già presenti in Dashboard e DashboardOrdini —
 * e per non doverle riallineare a ogni futura modifica delle colonne.
 */
export function useTableCards(ref) {
  useEffect(() => {
    const root = ref.current;
    if (!root) return;

    const stamp = () => {
      root.querySelectorAll('table').forEach((table) => {
        const headers = Array.from(table.querySelectorAll('thead th'), (th) =>
          th.textContent.trim()
        );
        if (headers.length === 0) return;

        table.querySelectorAll('tbody tr').forEach((row) => {
          Array.from(row.children).forEach((cell, i) => {
            // Le colonne senza intestazione (icone, azioni) restano prive di
            // etichetta: il CSS in quel caso non stampa nulla.
            if (headers[i]) cell.setAttribute('data-label', headers[i]);
          });
        });
      });
    };

    stamp();

    // I dati arrivano via fetch e i tab della Dashboard Ordini si scambiano
    // senza rimontare il contenitore: si riapplica a ogni mutazione del DOM.
    // Si osserva solo childList/subtree, non gli attributi, così le
    // setAttribute qui sopra non innescano un ciclo infinito.
    const observer = new MutationObserver(stamp);
    observer.observe(root, { childList: true, subtree: true });

    return () => observer.disconnect();
  }, [ref]);
}
