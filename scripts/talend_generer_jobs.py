"""
Projet ETICS - Etape 1.5 : genere les jobs Talend (Open Studio 8.0.1) a importer dans le projet LOCAL_PROJECT.

Pourquoi : un job Talend est un fichier XML (.item) + un fichier de proprietes (.properties).
La structure recopie celle des jobs du cours crees par ce Talend (Process_jointure pour le tMap,
LectureEcritureBDD pour tOracleOutput, LectureMetadonneesFichiers pour tOracleConnection) ; tOracleRow et
tRunJob suivent la definition des composants livree avec Talend (plugins/.../components).

Jobs generes (dossier ETICS dans Job Designs) :
  ETICS_00_Vider            vide les tables, enfants puis parents (un bloc PL/SQL dans un tOracleRow)
  ETICS_01_Documents        bd/documents.csv          -> DOCUMENTS
  ETICS_02_Locuteurs        bd/locuteurs.csv          -> LOCUTEURS
  ETICS_03_Repliques        bd/repliques.csv          -> REPLIQUES
  ETICS_04_Decisions        bd/decisions.csv          -> DECISIONS
  ETICS_05_Problemes        bd/problemes_qualite.csv  -> PROBLEMES_QUALITE
  ETICS_06_Metadonnees      documents/catalogue_documents.csv -> METADONNEES
  ETICS_10_Principal        enchaine 00 a 06 (tRunJob, contexte transmis)
Chaque job de chargement : connexion unique -> fichier CSV -> tMap (controles (C) du dictionnaire, ligne par
ligne) -> table cible ; les lignes refusees vont dans REJETS_CHARGEMENT (doc_id, table, regle, valeur).
Les controles qui comparent plusieurs lignes ou tables sont dans le fichier SQL des controles (etape 1.6).

Sortie : talend/import/ (clic droit Job Designs > Importer des elements) et talend/ETICS_jobs_talend.zip
Usage : python3 scripts/talend_generer_jobs.py   (depuis Projet_Etics_BD/Projet_Etics_BD)
Le mot de passe Oracle n'est pas ecrit : il se saisit dans Talend (onglet Contexts, variable ora_password,
dans le job principal : il est transmis aux jobs enfants).
"""
import hashlib
import shutil
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "talend" / "import"
PROJECT_DIR = OUT / "LOCAL_PROJECT"
DOSSIER_TALEND = "ETICS"
AUTHOR = "../../talend.project#_m6ilQNMZEfG7acJM4wWFVA"   # utilisateur du projet LOCAL_PROJECT
TALEND_PROJECT = (Path.home() / "Downloads/EI2D/2026-Talend-PB-M2/TOS_DI-20211109_1610-V8.0.1/"
                  "TOS_DI-macosx-cocoa-aarch64.app/Contents/MacOS/workspace/LOCAL_PROJECT/talend.project")
CONNEXION = "tDBConnection_1"

# Variables de contexte communes a tous les jobs ETICS
CONTEXTE = [
    ("dossier_bd", "id_String", str(ROOT / "bd")),
    ("ora_host", "id_String", "localhost"),
    ("ora_port", "id_String", "1521"),
    ("ora_service", "id_String", "FREEPDB1"),
    ("ora_schema", "id_String", "ETICS"),
    ("ora_user", "id_String", "etics"),
    ("ora_password", "id_Password", ""),
]

# Types Talend -> type Oracle accepte par Talend (fichier mapping_Oracle.xml du projet)
ORACLE_TYPES = {"id_String": "VARCHAR2", "id_Integer": "INT", "id_Long": "NUMBER", "id_Date": "DATE",
                "id_BigDecimal": "NUMBER", "CLOB": "CLOB"}


def stable_id(*parts):
    """Identifiant au format Talend, toujours le meme pour un meme job (reimport et tRunJob coherents)."""
    digest = hashlib.sha1("|".join(parts).encode()).hexdigest()
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    return "_" + "".join(alphabet[int(digest[i:i + 2], 16) % len(alphabet)] for i in range(0, 40, 2))[:22]


def attr(text):
    """Valeur d'attribut XML (les guillemets, <, > et & sont echappes)."""
    return escape(text, {'"': "&quot;"})


def q(text):
    """Chaine Java entre guillemets, comme Talend l'ecrit dans les parametres."""
    return '"' + text + '"'


def param(field, name, value, show=None):
    s = f'    <elementParameter field="{field}" name="{name}" value="{attr(value)}"'
    return s + (f' show="{show}"/>' if show is not None else "/>")


def column(name, typ, key=False, length=-1, pattern="", db_type=None):
    extra = f' sourceType="{db_type}"' if db_type else ""
    return (f'      <column comment="" key="{str(key).lower()}" length="{length}" name="{name}" '
            f'nullable="true" pattern="{attr(pattern)}" precision="0"{extra} '
            f'type="{typ}" usefulColumn="true"/>')


def talend_type(t):
    return "id_String" if t == "CLOB" else t


# ---------------------------------------------------------------- composants

def oracle_connection(x, y):
    """Composant unique de connexion Oracle (comme le job du cours LectureMetadonneesFichiers)."""
    return [f'  <node componentName="tOracleConnection" componentVersion="0.102" offsetLabelX="0" '
            f'offsetLabelY="0" posX="{x}" posY="{y}">',
            param("TEXT", "UNIQUE_NAME", CONNEXION, "false"),
            param("CLOSED_LIST", "CONNECTION_TYPE", "ORACLE_SERVICE_NAME"),
            param("CLOSED_LIST", "DB_VERSION", "ORACLE_18"),
            param("TEXT", "RAC_URL", q(""), "false"),
            param("CHECK", "USE_TNS_FILE", "false"),
            param("TEXT", "HOST", "context.ora_host"),
            param("TEXT", "TYPE", "Oracle", "false"),
            param("TEXT", "PORT", "context.ora_port"),
            param("TEXT", "DBNAME", "context.ora_service"),
            param("TEXT", "LOCAL_SERVICE_NAME", q(""), "false"),
            param("TEXT", "SCHEMA_DB", "context.ora_schema"),
            param("TEXT", "USER", "context.ora_user"),
            param("PASSWORD", "PASS", "context.ora_password"),
            param("CHECK", "USE_SSL", "false", "false"),
            param("ENCODING_TYPE", "ENCODING", q("ISO-8859-15"), "false"),
            param("TECHNICAL", "ENCODING:ENCODING_TYPE", "ISO-8859-15"),
            param("TEXT", "PROPERTIES", q("")),
            param("CHECK", "USE_SHARED_CONNECTION", "false"),
            param("CHECK", "SPECIFY_DATASOURCE_ALIAS", "false"),
            param("CHECK", "AUTO_COMMIT", "true"),
            param("TEXT", "LABEL", "Connexion ETICS"),
            "  </node>"]


def oracle_row(unique, label, query, x, y):
    """Requete SQL libre (ici un bloc PL/SQL) sur la connexion partagee."""
    return [f'  <node componentName="tOracleRow" componentVersion="0.102" offsetLabelX="0" '
            f'offsetLabelY="0" posX="{x}" posY="{y}">',
            param("TEXT", "UNIQUE_NAME", unique, "false"),
            param("TECHNICAL", "PROPERTY:PROPERTY_TYPE", "BUILT_IN"),
            param("CHECK", "USE_EXISTING_CONNECTION", "true"),
            param("COMPONENT_LIST", "CONNECTION", CONNEXION),
            param("TECHNICAL", "QUERYSTORE:QUERYSTORE_TYPE", "BUILT_IN"),
            param("MEMO_SQL", "QUERY", q(query)),
            param("CHECK", "DIE_ON_ERROR", "true"),
            param("CHECK", "PROPAGATE_RECORD_SET", "false"),
            param("CHECK", "USE_PREPAREDSTATEMENT", "false"),
            param("TEXT", "COMMIT_EVERY", "10000"),
            param("TEXT", "LABEL", label),
            param("TEXT", "CONNECTION_FORMAT", "row"),
            f'    <metadata connector="FLOW" name="{unique}"/>',
            "  </node>"]


def file_input(unique, label, filename_expr, columns, x, y, meta=None):
    """meta : nom de la metadonnee du referentiel dont on reprend le schema (le chemin reste dans le contexte)."""
    lines = [f'  <node componentName="tFileInputDelimited" componentVersion="0.102" offsetLabelX="0" '
             f'offsetLabelY="0" posX="{x}" posY="{y}">',
             param("TEXT", "UNIQUE_NAME", unique, "false"),
             param("TECHNICAL", "PROPERTY:PROPERTY_TYPE", "BUILT_IN")]
    if meta:
        ref = f"{stable_id('meta', meta)} - {meta}"
        lines += [param("TECHNICAL", "SCHEMA:SCHEMA_TYPE", "REPOSITORY", "false"),
                  param("TECHNICAL", "SCHEMA:REPOSITORY_SCHEMA_TYPE", ref, "false")]
    lines += [param("FILE", "FILENAME", filename_expr),
             param("CHECK", "CSV_OPTION", "true"),
             param("TEXT", "ROWSEPARATOR", q("\\n"), "false"),
             param("OPENED_LIST", "CSVROWSEPARATOR", q("\\n")),
             param("TEXT", "FIELDSEPARATOR", q(",")),
             param("TEXT", "ESCAPE_CHAR", q('\\"')),
             param("TEXT", "TEXT_ENCLOSURE", q('\\"')),
             param("TEXT", "HEADER", "1"),
             param("TEXT", "FOOTER", "0"),
             param("TEXT", "LIMIT", ""),
             param("CHECK", "REMOVE_EMPTY_ROW", "true"),
             param("CHECK", "UNCOMPRESS", "false"),
             param("CHECK", "DIE_ON_ERROR", "true"),
             param("CHECK", "ADVANCED_SEPARATOR", "false"),
             param("CHECK", "RANDOM", "false", "false"),
             param("CHECK", "TRIMALL", "false"),
             param("CHECK", "CHECK_FIELDS_NUM", "false"),
             param("CHECK", "CHECK_DATE", "false"),
             param("ENCODING_TYPE", "ENCODING", q("UTF-8")),
             param("TECHNICAL", "ENCODING:ENCODING_TYPE", "UTF-8"),
             param("CHECK", "SPLITRECORD", "false", "false"),
             param("CHECK", "ENABLE_DECODE", "false"),
             param("TEXT", "LABEL", label),
             param("TEXT", "CONNECTION_FORMAT", "row"),
             f'    <metadata connector="FLOW"{f" label=" + chr(34) + meta + chr(34) if meta else ""} name="{unique}">']
    lines += [column(c, "id_String", length=100000) for c in columns]
    lines += ["    </metadata>", "  </node>"]
    return lines


def log_row(unique, label, cols, x, y):
    """Affiche les lignes recues dans la console Run, sous forme de tableau (comme Job1 du cours)."""
    lines = [f'  <node componentName="tLogRow" componentVersion="0.101" offsetLabelX="0" offsetLabelY="0" '
             f'posX="{x}" posY="{y}">',
             param("TEXT", "UNIQUE_NAME", unique, "false"),
             param("RADIO", "BASIC_MODE", "false"),
             param("RADIO", "TABLE_PRINT", "true"),
             param("RADIO", "VERTICAL", "false"),
             param("CHECK", "PRINT_CONTENT_WITH_LOG4J", "true"),
             param("TEXT", "SCHEMA_OPT_NUM", "100", "false"),
             param("TEXT", "LABEL", label),
             param("TEXT", "CONNECTION_FORMAT", "row"),
             f'    <metadata connector="FLOW" name="{unique}">']
    lines += [column(c, talend_type(t)) for c, t, _ in cols]
    lines += ["    </metadata>", "  </node>"]
    return lines


def file_output(unique, label, filename_expr, cols, x, y):
    lines = [f'  <node componentName="tFileOutputDelimited" componentVersion="0.101" offsetLabelX="0" '
             f'offsetLabelY="0" posX="{x}" posY="{y}">',
             param("TEXT", "UNIQUE_NAME", unique, "false"),
             param("CHECK", "USESTREAM", "false"),
             param("FILE", "FILENAME", filename_expr),
             param("TEXT", "ROWSEPARATOR", q("\\n")),
             param("TEXT", "FIELDSEPARATOR", q(";")),
             param("CHECK", "APPEND", "false"),
             param("CHECK", "INCLUDEHEADER", "true"),
             param("CHECK", "COMPRESS", "false"),
             param("CHECK", "ADVANCED_SEPARATOR", "false"),
             param("CHECK", "CSV_OPTION", "true"),
             param("TEXT", "ESCAPE_CHAR", q('\\"')),
             param("TEXT", "TEXT_ENCLOSURE", q('\\"')),
             param("CHECK", "CREATE", "true"),
             param("CHECK", "SPLIT", "false"),
             param("CHECK", "FLUSHONROW", "false"),
             param("CHECK", "ROW_MODE", "false"),
             param("ENCODING_TYPE", "ENCODING", q("UTF-8")),
             param("TECHNICAL", "ENCODING:ENCODING_TYPE", "UTF-8"),
             param("CHECK", "DELETE_EMPTYFILE", "false"),
             param("CHECK", "FILE_EXIST_EXCEPTION", "false"),
             param("TEXT", "LABEL", label),
             param("TEXT", "CONNECTION_FORMAT", "row"),
             f'    <metadata connector="FLOW" name="{unique}">']
    lines += [column(c, talend_type(t)) for c, t, _ in cols]
    lines += ["    </metadata>", "  </node>"]
    return lines


# ---------------------------------------------------------------- metadonnees du referentiel (Metadata > File delimited)

def metadata_item(nom, chemin, colonnes):
    """Metadonnee de fichier delimite (format des metadonnees du cours, ex. MetadoneesClient)."""
    conn, pkg, table = stable_id("conn", nom), stable_id("pkg", nom), stable_id("table", nom)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<xmi:XMI xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
             'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
             'xmlns:TalendMetadata="http://www.talend.org/metadata/connection/2010" '
             'xmlns:orgomg.cwm.resource.record="http:///orgomg/cwm/resource/record.ecore">',
             f'  <TalendMetadata:DelimitedFileConnection xmi:id="{conn}" name="{nom}" dataPackage="{pkg}" '
             f'Server="Localhost 127.0.0.1" FilePath="{attr(chemin)}" Encoding="UTF-8" '
             f'FieldSeparatorValue="{attr(q(","))}" RowSeparatorValue="{attr(q(chr(92) + "n"))}" UseHeader="true" '
             f'HeaderValue="1" FirstLineCaption="true" EscapeType="CSV" TextEnclosure="{attr(q(chr(92) + chr(34)))}" '
             f'CsvOption="true"/>',
             f'  <orgomg.cwm.resource.record:RecordFile xmi:id="{pkg}" name="default" dataManager="{conn}">',
             f'    <ownedElement xsi:type="TalendMetadata:MetadataTable" xmi:id="{table}" '
             f'id="{stable_id("tableid", nom)}" label="{nom}">']
    lines += [f'      <feature xsi:type="TalendMetadata:MetadataColumn" xmi:id="{stable_id("col", nom, c)}" '
              f'label="{c}" length="100000" talendType="id_String"/>' for c in colonnes]
    lines += ["    </ownedElement>", "  </orgomg.cwm.resource.record:RecordFile>", "</xmi:XMI>"]
    return "\n".join(lines) + "\n"


def metadata_properties(nom, description):
    pid, iid, sid, prop = (stable_id("meta", nom), stable_id("metaitem", nom), stable_id("metastate", nom),
                           stable_id("metaprop", nom))
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000+0100")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<xmi:XMI xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
             'xmlns:TalendProperties="http://www.talend.org/properties">',
             f'  <TalendProperties:Property xmi:id="{prop}" id="{pid}" label="{nom}" purpose="{attr(description)}" '
             f'description="{attr(description)}" version="0.1" statusCode="" item="{iid}" displayName="{nom}">',
             f'    <author href="{AUTHOR}"/>']
    lines += [f'    <additionalProperties xmi:id="{stable_id(nom, k)}" key="{k}" value="{v}"/>'
              for k, v in [("created_product_fullname", "Talend Open Studio for Data Integration"),
                           ("created_product_version", "8.0.1.20211109_1610"), ("created_date", now),
                           ("modified_product_fullname", "Talend Open Studio for Data Integration"),
                           ("modified_product_version", "8.0.1.20211109_1610"), ("modified_date", now)]]
    lines += ["  </TalendProperties:Property>",
              f'  <TalendProperties:ItemState xmi:id="{sid}" path="{DOSSIER_TALEND}"/>',
              f'  <TalendProperties:DelimitedFileConnectionItem xmi:id="{iid}" property="{prop}" state="{sid}">',
              f'    <connection href="{nom}_0.1.item#{stable_id("conn", nom)}"/>',
              "  </TalendProperties:DelimitedFileConnectionItem>", "</xmi:XMI>"]
    return "\n".join(lines) + "\n"


def oracle_output(unique, label, table, action, cols, x, y):
    """cols : liste (nom, type, cle). La connexion vient de tDBConnection_1."""
    lines = [f'  <node componentName="tOracleOutput" componentVersion="0.102" offsetLabelX="0" '
             f'offsetLabelY="0" posX="{x}" posY="{y}">',
             param("TEXT", "UNIQUE_NAME", unique, "false"),
             param("CHECK", "USE_EXISTING_CONNECTION", "true"),
             param("COMPONENT_LIST", "CONNECTION", CONNEXION),
             param("CLOSED_LIST", "CONNECTION_TYPE", "ORACLE_SERVICE_NAME", "false"),
             param("CLOSED_LIST", "DB_VERSION", "ORACLE_18", "false"),
             param("TEXT", "HOST", "context.ora_host", "false"),
             param("TEXT", "PORT", "context.ora_port", "false"),
             param("TEXT", "TYPE", "Oracle", "false"),
             param("TEXT", "DBNAME", "context.ora_service", "false"),
             param("TEXT", "TABLESCHEMA", "context.ora_schema", "false"),
             param("TEXT", "USER", "context.ora_user", "false"),
             param("PASSWORD", "PASS", "context.ora_password", "false"),
             param("DBTABLE", "TABLE", q(table)),
             param("CLOSED_LIST", "TABLE_ACTION", "NONE"),
             param("CLOSED_LIST", "DATA_ACTION", action),
             param("CHECK", "DIE_ON_ERROR", "true"),
             param("MAPPING_TYPE", "MAPPING", "oracle_id", "false"),
             param("TEXT", "PROPERTIES", q("")),
             param("TEXT", "COMMIT_EVERY", "10000"),
             '    <elementParameter field="TABLE" name="ADD_COLS"/>',
             param("CHECK", "USE_FIELD_OPTIONS", "false"),
             '    <elementParameter field="TABLE" name="FIELD_OPTIONS" show="false">']
    for name, _, key in cols:
        lines += [f'      <elementValue elementRef="SCHEMA_COLUMN" value="{name}"/>',
                  f'      <elementValue elementRef="UPDATE_KEY" value="{str(key).lower()}"/>',
                  '      <elementValue elementRef="DELETE_KEY" value="false"/>',
                  f'      <elementValue elementRef="UPDATABLE" value="{str(not key).lower()}"/>',
                  '      <elementValue elementRef="INSERTABLE" value="true"/>']
    lines += ["    </elementParameter>",
              param("CHECK", "USE_HINT_OPTIONS", "false"),
              '    <elementParameter field="TABLE" name="HINT_OPTIONS" show="false"/>',
              param("CHECK", "CONVERT_COLUMN_TABLE_TO_UPPERCASE", "true"),
              param("CHECK", "CONTAIN_BLOB_FROM_OTHER_DB", "false"),
              param("CHECK", "ENABLE_DEBUG_MODE", "false"),
              param("CHECK", "USE_BATCH_SIZE", "true" if action == "INSERT" else "false"),
              param("TEXT", "BATCH_SIZE", "1000"),
              param("CHECK", "SUPPORT_NULL_WHERE", "false"),
              param("CHECK", "USE_TIMESTAMP_FOR_DATE_TYPE", "false"),
              param("CHECK", "TRIM_CHAR", "true"),
              param("TEXT", "LABEL", label),
              param("TEXT", "CONNECTION_FORMAT", "row"),
              f'    <metadata connector="FLOW" name="{unique}">']
    lines += [column(n, talend_type(t), key=k, pattern=q("yyyy-MM-dd") if t == "id_Date" else "",
                     db_type=ORACLE_TYPES[t]) for n, t, k in cols]
    lines += ["    </metadata>", "  </node>"]
    return lines


def tmap(unique, input_name, input_cols, variables, outputs, x, y):
    """variables : [(nom, type, expression)] ; outputs : [(nom, filtre, [(colonne, type, expression)])]."""
    lines = [f'  <node componentName="tMap" componentVersion="2.1" offsetLabelX="0" offsetLabelY="0" '
             f'posX="{x}" posY="{y}">',
             param("TEXT", "UNIQUE_NAME", unique, "false"),
             param("EXTERNAL", "MAP", ""),
             param("CLOSED_LIST", "LINK_STYLE", "AUTO"),
             param("DIRECTORY", "TEMPORARY_DATA_DIRECTORY", ""),
             param("CHECK", "DIE_ON_ERROR", "true", "false"),
             param("CHECK", "LKUP_PARALLELIZE", "false", "false"),
             param("TEXT", "LEVENSHTEIN", "0", "false"),
             param("TEXT", "JACCARD", "0", "false"),
             param("CHECK", "ENABLE_AUTO_CONVERT_TYPE", "false", "false"),
             param("TEXT", "ROWS_BUFFER_SIZE", "2000000"),
             param("CHECK", "CHANGE_HASH_AND_EQUALS_FOR_BIGDECIMAL", "true"),
             param("TEXT", "CONNECTION_FORMAT", "row")]
    for name, _, cols in outputs:
        lines.append(f'    <metadata connector="FLOW" label="{name}" name="{name}">')
        lines += [column(c, talend_type(t), pattern=q("yyyy-MM-dd") if t == "id_Date" else "")
                  for c, t, _ in cols]
        lines.append("    </metadata>")
    lines += ['    <nodeData xsi:type="TalendMapper:MapperData">', "      <uiProperties/>",
              '      <varTables sizeState="INTERMEDIATE" name="Var">']
    lines += [f'        <mapperTableEntries name="{n}" expression="{attr(e)}" type="{t}" nullable="true"/>'
              for n, t, e in variables]
    lines.append("      </varTables>")
    for name, filtre, cols in outputs:
        lines.append(f'      <outputTables sizeState="INTERMEDIATE" name="{name}" '
                     f'expressionFilter="{attr(filtre)}" activateExpressionFilter="true">')
        lines += [f'        <mapperTableEntries name="{c}" expression="{attr(e)}" type="{talend_type(t)}" '
                  f'nullable="true"/>' for c, t, e in cols]
        lines.append("      </outputTables>")
    lines.append(f'      <inputTables sizeState="INTERMEDIATE" name="{input_name}" '
                 f'matchingMode="UNIQUE_MATCH" lookupMode="LOAD_ONCE">')
    lines += [f'        <mapperTableEntries name="{c}" type="id_String" nullable="true"/>' for c in input_cols]
    lines += ["      </inputTables>", "    </nodeData>", "  </node>"]
    return lines


def run_job(unique, child_label, x, y):
    """Lance un job enfant en lui transmettant tout le contexte (dont le mot de passe)."""
    return [f'  <node componentName="tRunJob" componentVersion="0.101" offsetLabelX="0" offsetLabelY="0" '
            f'posX="{x}" posY="{y}">',
            param("TEXT", "UNIQUE_NAME", unique, "false"),
            param("CHECK", "USE_DYNAMIC_JOB", "false"),
            param("PROCESS_TYPE", "PROCESS", child_label),
            param("TECHNICAL", "PROCESS:PROCESS_TYPE_PROCESS", stable_id("process", child_label)),
            param("TECHNICAL", "PROCESS:PROCESS_TYPE_CONTEXT", "Default"),
            param("TECHNICAL", "PROCESS:PROCESS_TYPE_VERSION", "Latest"),
            param("CHECK", "USE_INDEPENDENT_PROCESS", "false"),
            param("CHECK", "DIE_ON_CHILD_ERROR", "true"),
            param("CHECK", "TRANSMIT_WHOLE_CONTEXT", "true"),
            param("CHECK", "PROPAGATE_CHILD_RESULT", "false"),
            param("CHECK", "PRINT_PARAMETER", "false"),
            param("CHECK", "USE_DYNAMIC_CONTEXT", "false"),
            '    <elementParameter field="TABLE" name="CONTEXTPARAMS"/>',
            param("TEXT", "LABEL", child_label),
            param("TEXT", "CONNECTION_FORMAT", "row"),
            f'    <metadata connector="FLOW" name="{unique}"/>',
            "  </node>"]


def connection(label, source, target, output_id=None):
    oid = f' outputId="{output_id}"' if output_id else ""
    return [f'  <connection connectorName="FLOW" label="{label}" lineStyle="0" metaname="{label if output_id else source}" '
            f'offsetLabelX="0" offsetLabelY="0"{oid} source="{source}" target="{target}">',
            param("CHECK", "MONITOR_CONNECTION", "false"),
            param("TEXT", "UNIQUE_NAME", label, "false"),
            "  </connection>"]


def on_subjob_ok(n, source, target):
    return [f'  <connection connectorName="SUBJOB_OK" label="OnSubjobOk" lineStyle="1" metaname="{source}" '
            f'offsetLabelX="0" offsetLabelY="0" source="{source}" target="{target}">',
            param("TEXT", "UNIQUE_NAME", f"OnSubjobOk{n}", "false"),
            "  </connection>"]


def process(nodes, connections, subjobs, contexte=None):
    contexte = contexte or CONTEXTE
    head = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<talendfile:ProcessType xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:TalendMapper="http://www.talend.org/mapper" '
            'xmlns:talendfile="platform:/resource/org.talend.model/model/TalendFile.xsd" defaultContext="Default" '
            'jobType="Standard">',
            '  <context confirmationNeeded="false" name="Default">']
    head += [f'    <contextParameter comment="" name="{n}" prompt="{n}?" promptNeeded="false" type="{t}" '
             f'value="{attr(v)}"/>' for n, t, v in contexte]
    head += ["  </context>", "  <parameters>",
             param("CLOSED_LIST", "LOG4J_RUN_LEVEL", "Info", "false"),
             param("CHECK", "IMPLICITCONTEXT_USE_PROJECT_SETTINGS", "true", "false"),
             param("CHECK", "STATANDLOG_USE_PROJECT_SETTINGS", "true", "false"),
             param("CHECK", "MULTI_THREAD_EXECATION", "false"),
             param("CHECK", "IMPLICIT_TCONTEXTLOAD", "false"),
             param("CHECK", "ON_STATCATCHER_FLAG", "false"),
             param("CHECK", "ON_LOGCATCHER_FLAG", "false"),
             param("CHECK", "ON_METERCATCHER_FLAG", "false"),
             "  </parameters>"]
    tail = []
    for first_node in subjobs:
        tail += ["  <subjob>", param("TEXT", "UNIQUE_NAME", first_node, "false"),
                 param("COLOR", "SUBJOB_TITLE_COLOR", "92;131;150", "false"),
                 param("COLOR", "SUBJOB_COLOR", "207;226;236"), "  </subjob>"]
    tail.append("</talendfile:ProcessType>")
    return "\n".join(head + [l for n in nodes for l in n] + [l for c in connections for l in c] + tail) + "\n"


def properties(label, purpose, description):
    pid = stable_id("process", label)
    iid, sid, prop = stable_id("item", label), stable_id("state", label), stable_id("property", label)
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000+0100")
    adds = [("created_product_fullname", "Talend Open Studio for Data Integration"),
            ("created_product_version", "8.0.1.20211109_1610"), ("created_date", now),
            ("modified_product_fullname", "Talend Open Studio for Data Integration"),
            ("modified_product_version", "8.0.1.20211109_1610"), ("modified_date", now)]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<xmi:XMI xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
             'xmlns:TalendProperties="http://www.talend.org/properties">',
             f'  <TalendProperties:Property xmi:id="{prop}" id="{pid}" label="{label}" purpose="{attr(purpose)}" '
             f'description="{attr(description)}" version="0.1" statusCode="" item="{iid}" displayName="{label}">',
             f'    <author href="{AUTHOR}"/>']
    lines += [f'    <additionalProperties xmi:id="{stable_id(label, k)}" key="{k}" value="{v}"/>' for k, v in adds]
    lines += ["  </TalendProperties:Property>",
              f'  <TalendProperties:ItemState xmi:id="{sid}" path="{DOSSIER_TALEND}"/>',
              f'  <TalendProperties:ProcessItem xmi:id="{iid}" property="{prop}" state="{sid}">',
              f'    <process href="{label}_0.1.item#/"/>',
              "  </TalendProperties:ProcessItem>", "</xmi:XMI>"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- aides pour les expressions Java

def s(col):
    """Valeur texte de la colonne d'entree, jamais null."""
    return f'(row1.{col} == null ? "" : row1.{col})'


def dans(col, valeurs):
    liste = ", ".join(q(v) for v in valeurs)
    return f"java.util.Arrays.asList({liste}).contains({s(col)})"


def entier_positif(col):
    return f'{s(col)}.matches("0*[1-9][0-9]*")'


def entier(col):
    return f'{s(col)}.matches("[0-9]+")'


def vide_null(col):
    return f'{s(col)}.isEmpty() ? null : row1.{col}'


def booleen(col):
    return f'{s(col)}.equals("True") ? 1 : 0'


def nombre(col):
    """Nombre decimal ecrit par Python (ex. 0.149, 1e-06)."""
    return f'{s(col)}.matches("-?[0-9]+(\\\\.[0-9]+)?([eE][-+]?[0-9]+)?")'


def decimal(col):
    return f'{s(col)}.isEmpty() ? null : new java.math.BigDecimal(row1.{col})'


def entre_0_et_1(col):
    return f'{nombre(col)} && Double.parseDouble({s(col)}) >= 0 && Double.parseDouble({s(col)}) <= 1'


def chaine_ternaire(items, defaut):
    expr = defaut
    for cond, val in reversed(items):
        expr = f"({cond}) ? {val} : {expr}"
    return expr


ROLES = ["enqueteur", "interroge", "inconnu"]
METHODES = ["couche texte du PDF", "OCR DocumentCloud (PDF scanne)", "couche texte du PDF (faible)",
            "OCR local tesseract (PDF scanne)"]
FORMATS = ["NOM: texte", "NOM seul sur sa ligne", "Q/A", "aucun locuteur detecte (blocs)",
           "NOM texte (sans deux-points)"]   # ajoute le 3 dec. 2026 (OCR local)
NATURES = ["decision du juge", "requete d'une partie"]
ISSUES = ["accordee", "rejetee", "partielle", "reportee", "indeterminee", "sans objet (requete)"]
PROBLEMES = ["PDF scanne sans texte", "locuteurs abreges", "locuteurs non identifies", "issue non trouvee",
             "passages caviardes", "texte inexploitable", "doublon", "repliques fusionnees",
             "alternance Q/A douteuse"]
MENTIONS = ["mentionne_miranda", "mentionne_involontaire", "mentionne_menaces", "mentionne_promesses",
            "mentionne_tromperie"]
DATE_ISO = '"[0-9]{4}-[0-9]{2}-[0-9]{2}"'
DETOX = ["toxicity", "severe_toxicity", "obscene", "identity_attack", "insult", "threat", "sexual_explicit"]
DETOX_ENQ = ["toxicity", "severe_toxicity", "identity_attack", "insult", "threat"]
VERDICTS = ["bon", "mauvais", "toxique"]
CATEGORIES_TAC = ["menace", "fausse_promesse", "affirmation_preuves", "minimisation", "pression_psychologique",
                  "humiliation_insulte", "non_respect_droits", "discrimination"]

# ---------------------------------------------------------------- description des jobs de chargement
# controles : (regle du dictionnaire, condition Java "la ligne viole la regle", colonne a montrer dans le rejet)
# sortie    : (colonne Oracle, type, expression Java, cle pour insert-or-update)

JOBS = [
    {
        "label": "ETICS_01_Documents", "fichier": 'context.dossier_bd + "/documents.csv"', "nom_fichier": "documents.csv",
        "table": "DOCUMENTS", "action": "INSERT_OR_UPDATE", "doc_id": "doc_id",
        "colonnes": ["doc_id", "type_document", "documentcloud_id", "titre", "nb_pages", "source_declaree",
                     "url_page", "url_pdf", "fichier_local", "date_collecte", "methode_extraction", "nb_mots",
                     "format_transcription", "nb_locuteurs", "nb_repliques", "exploitable"],
        "controles": [
            ("R_DOC_DOCID_03", f'!{s("doc_id")}.matches("(INT|DEC)[0-9]{{3}}")', "doc_id"),
            ("R_DOC_DOCID_04", f'{s("doc_id")}.startsWith("INT") != {s("type_document")}.equals("interrogatoire")',
             "type_document"),
            ("R_DOC_DOCUMENTCLOUDID_02", f"!{entier_positif('documentcloud_id')}", "documentcloud_id"),
            ("R_DOC_TITRE_02", f'{s("titre")}.isEmpty() || !{s("titre")}.equals({s("titre")}.trim())', "titre"),
            ("R_DOC_NBPAGES_02", f"!{entier_positif('nb_pages')}", "nb_pages"),
            ("R_DOC_SOURCEDECLAREE_02", f'!{s("source_declaree")}.equals({s("source_declaree")}.trim())',
             "source_declaree"),
            ("R_DOC_URLPAGE_02", f'!{s("url_page")}.startsWith("https://")', "url_page"),
            ("R_DOC_URLPDF_02", f'!{s("url_pdf")}.matches("https://.*\\\\.pdf")', "url_pdf"),
            ("R_DOC_FICHIERLOCAL_02", f'{s("fichier_local")}.contains("\\\\")', "fichier_local"),
            ("R_DOC_FICHIERLOCAL_03", f'!{s("fichier_local")}.endsWith("/" + {s("doc_id")} + ".pdf")',
             "fichier_local"),
            ("R_DOC_DATECOLLECTE_02", f'!{s("date_collecte")}.matches({DATE_ISO}) || '
                                      f'{s("date_collecte")}.compareTo(TalendDate.getDate("yyyy-MM-dd")) > 0',
             "date_collecte"),
            ("R_DOC_METHODEEXTRACTION_02", f"!{dans('methode_extraction', METHODES)}", "methode_extraction"),
            ("R_DOC_NBMOTS_02", f"!{entier('nb_mots')}", "nb_mots"),
            ("R_DOC_FORMATTRANSCRIPTION_02",
             f'{s("type_document")}.equals("interrogatoire") && !{dans("format_transcription", FORMATS)}',
             "format_transcription"),
            ("R_DOC_FORMATTRANSCRIPTION_03",
             f'{s("type_document")}.equals("decision") && !{s("format_transcription")}.isEmpty()',
             "format_transcription"),
            ("R_DOC_EXPLOITABLE_02", f'{s("exploitable")}.equals("True") && Integer.parseInt({s("nb_mots")}) < 200',
             "nb_mots"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", True),
            ("type_document", "id_String", "row1.type_document", False),
            ("documentcloud_id", "id_Long", "Long.parseLong(row1.documentcloud_id)", False),
            ("titre", "id_String", "row1.titre", False),
            ("nb_pages", "id_Integer", "Integer.parseInt(row1.nb_pages)", False),
            ("source_declaree", "id_String", vide_null("source_declaree"), False),
            ("url_page", "id_String", "row1.url_page", False),
            ("url_pdf", "id_String", "row1.url_pdf", False),
            ("fichier_local", "id_String", "row1.fichier_local", False),
            ("date_collecte", "id_Date", 'TalendDate.parseDate("yyyy-MM-dd", row1.date_collecte)', False),
            ("methode_extraction", "id_String", "row1.methode_extraction", False),
            ("nb_mots", "id_Integer", "Integer.parseInt(row1.nb_mots)", False),
            ("format_transcription", "id_String", vide_null("format_transcription"), False),
            ("nb_locuteurs", "id_Integer", "Integer.parseInt(row1.nb_locuteurs)", False),
            ("nb_repliques", "id_Integer", "Integer.parseInt(row1.nb_repliques)", False),
            ("exploitable", "id_Integer", booleen("exploitable"), False),
        ],
    },
    {
        "label": "ETICS_02_Locuteurs", "fichier": 'context.dossier_bd + "/locuteurs.csv"', "nom_fichier": "locuteurs.csv",
        "table": "LOCUTEURS", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "locuteur", "role", "nb_repliques", "nb_mots", "part_questions"],
        "controles": [
            ("R_LOC_DOCID_02", f'!{s("doc_id")}.matches("INT[0-9]{{3}}")', "doc_id"),
            ("R_LOC_LOCUTEUR_03", f'{s("locuteur")}.isEmpty() || !{s("locuteur")}.equals({s("locuteur")}.trim()) '
                                  f'|| {s("locuteur")}.endsWith(":")', "locuteur"),
            ("R_LOC_ROLE_01", f"!{dans('role', ROLES)}", "role"),
            ("R_LOC_ROLE_02", f'{s("locuteur")}.equals("INCONNU") != {s("role")}.equals("inconnu")', "role"),
            ("R_LOC_NBREPLIQUES_01", f"!{entier_positif('nb_repliques')}", "nb_repliques"),
            ("R_LOC_NBMOTS_01", f"!{entier('nb_mots')}", "nb_mots"),
            ("R_LOC_PARTQUESTIONS_02", f'!{s("part_questions")}.matches("[0-9]+(\\\\.[0-9]+)?") || '
                                       f'Double.parseDouble({s("part_questions")}) > 1', "part_questions"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("locuteur", "id_String", "row1.locuteur", False),
            ("role", "id_String", "row1.role", False),
            ("nb_repliques", "id_Integer", "Integer.parseInt(row1.nb_repliques)", False),
            ("nb_mots", "id_Integer", "Integer.parseInt(row1.nb_mots)", False),
            ("part_questions", "id_BigDecimal", "new java.math.BigDecimal(row1.part_questions)", False),
        ],
    },
    {
        "label": "ETICS_03_Repliques", "fichier": 'context.dossier_bd + "/repliques.csv"', "nom_fichier": "repliques.csv",
        "table": "REPLIQUES", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["replique_id", "doc_id", "rang", "locuteur", "role", "texte", "nb_mots", "est_question"],
        "controles": [
            ("R_REP_REPLIQUEID_02", f'!{s("replique_id")}.matches("INT[0-9]{{3}}_R[0-9]{{5}}")', "replique_id"),
            ("R_REP_REPLIQUEID_03", f'!{s("replique_id")}.startsWith({s("doc_id")} + "_R")', "replique_id"),
            ("R_REP_RANG_01", f"!{entier_positif('rang')}", "rang"),
            ("R_REP_ROLE_01", f"!{dans('role', ROLES)}", "role"),
            ("R_REP_TEXTE_02", f'{s("texte")}.trim().isEmpty()', "replique_id"),
            ("R_REP_NBMOTS_02", f"!{entier_positif('nb_mots')} || Integer.parseInt({s('nb_mots')}) != "
                                f'{s("texte")}.trim().split("[\\\\s\\\\u00a0\\\\u1680\\\\u2000-\\\\u200a\\\\u2028'
                                f'\\\\u2029\\\\u202f\\\\u205f\\\\u3000\\\\u001c-\\\\u001f\\\\u0085]+").length',
             "nb_mots"),
            ("R_REP_ESTQUESTION_02", f'{s("est_question")}.equals("True") != {s("texte")}.contains("?")',
             "est_question"),
        ],
        "sortie": [
            ("replique_id", "id_String", "row1.replique_id", False),
            ("doc_id", "id_String", "row1.doc_id", False),
            ("rang", "id_Integer", "Integer.parseInt(row1.rang)", False),
            ("locuteur", "id_String", "row1.locuteur", False),
            ("role", "id_String", "row1.role", False),
            ("texte", "CLOB", "row1.texte", False),
            ("nb_mots", "id_Integer", "Integer.parseInt(row1.nb_mots)", False),
            ("est_question", "id_Integer", booleen("est_question"), False),
        ],
    },
    {
        "label": "ETICS_04_Decisions", "fichier": 'context.dossier_bd + "/decisions.csv"', "nom_fichier": "decisions.csv",
        "table": "DECISIONS", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "nature", "issue_requete", "phrase_conclusion", *MENTIONS],
        "controles": [
            ("R_DEC_DOCID_02", f'!{s("doc_id")}.matches("DEC[0-9]{{3}}")', "doc_id"),
            ("R_DEC_NATURE_02", f"!{dans('nature', NATURES)}", "nature"),
            ("R_DEC_ISSUEREQUETE_01", f"!{dans('issue_requete', ISSUES)}", "issue_requete"),
            ("R_DEC_ISSUEREQUETE_02", f'{s("nature")}.equals("requete d\'une partie") != '
                                      f'{s("issue_requete")}.equals("sans objet (requete)")', "issue_requete"),
            # Non vide si l'issue est connue ; une requete "sans objet" n'a pas de phrase de conclusion
            ("R_DEC_PHRASECONCLUSION_02", f'!java.util.Arrays.asList("indeterminee", "sans objet (requete)")'
                                          f'.contains({s("issue_requete")}) && {s("phrase_conclusion")}.isEmpty()',
             "issue_requete"),
            ("R_DEC_MENTIONNES_02", " || ".join(f'!{dans(m, ["True", "False"])}' for m in MENTIONS),
             "mentionne_miranda"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("nature", "id_String", "row1.nature", False),
            ("issue_requete", "id_String", "row1.issue_requete", False),
            ("phrase_conclusion", "id_String", vide_null("phrase_conclusion"), False),
            *[(m, "id_Integer", booleen(m), False) for m in MENTIONS],
        ],
    },
    {
        "label": "ETICS_05_Problemes", "fichier": 'context.dossier_bd + "/problemes_qualite.csv"',
        "nom_fichier": "problemes_qualite.csv", "table": "PROBLEMES_QUALITE", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["probleme_id", "doc_id", "probleme", "detail"],
        "controles": [
            ("R_PBQ_PROBLEMEID_02", f"!{entier_positif('probleme_id')}", "probleme_id"),
            ("R_PBQ_PROBLEME_01", f"!{dans('probleme', PROBLEMES)}", "probleme"),
        ],
        "sortie": [
            ("probleme_id", "id_Integer", "Integer.parseInt(row1.probleme_id)", False),
            ("doc_id", "id_String", "row1.doc_id", False),
            ("probleme", "id_String", "row1.probleme", False),
            ("detail", "id_String", vide_null("detail"), False),
        ],
    },
    {
        # Regles R_MET_* : nouvelle table, regles a ajouter au dictionnaire
        "label": "ETICS_06_Metadonnees", "fichier": 'context.dossier_bd + "/../documents/catalogue_documents.csv"',
        "nom_fichier": "catalogue_documents.csv", "table": "METADONNEES", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "type_document", "documentcloud_id", "titre", "nb_pages", "source_declaree", "langue",
                     "date_publication", "url_page", "url_pdf", "fichier_local", "taille_ko", "date_collecte",
                     "statut"],
        "controles": [
            ("R_MET_DOCID_01", f'!{s("doc_id")}.matches("(INT|DEC)[0-9]{{3}}")', "doc_id"),
            ("R_MET_LANGUE_01", f'!{s("langue")}.matches("[a-z]{{3}}")', "langue"),
            ("R_MET_DATEPUBLICATION_01", f'!{s("date_publication")}.isEmpty() && '
                                         f'!{s("date_publication")}.matches({DATE_ISO})', "date_publication"),
            ("R_MET_TAILLEKO_01", f"!{entier('taille_ko')}", "taille_ko"),
            ("R_MET_STATUT_01", f'{s("statut")}.trim().isEmpty()', "statut"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("langue", "id_String", vide_null("langue"), False),
            ("date_publication", "id_Date", f'{s("date_publication")}.isEmpty() ? null : '
                                            'TalendDate.parseDate("yyyy-MM-dd", row1.date_publication)', False),
            ("taille_ko", "id_Integer", "Integer.parseInt(row1.taille_ko)", False),
            ("statut_collecte", "id_String", "row1.statut", False),
        ],
    },
    {
        # Etape 2 : fiche remplie par le LLM (05_llm_fiches.py). Regles R_FIC_* : a ajouter au dictionnaire.
        "label": "ETICS_07_Fiches", "fichier": 'context.dossier_bd + "/fiches_llm.csv"', "nom_fichier": "fiches_llm.csv",
        "table": "FICHES_LLM", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "personne_interrogee", "statut_personne", "agence", "date_interrogatoire", "infraction",
                     "droits_miranda_lus", "avocat_demande", "avocat_present", "resume", "modele"],
        "controles": [
            ("R_FIC_DOCID_01", f'!{s("doc_id")}.matches("INT[0-9]{{3}}")', "doc_id"),
            ("R_FIC_STATUT_01", f"!{dans('statut_personne', ['suspect', 'temoin', 'victime', 'inconnu'])}",
             "statut_personne"),
            ("R_FIC_DATE_01", f'!{s("date_interrogatoire")}.isEmpty() && '
                              f'!{s("date_interrogatoire")}.matches({DATE_ISO})', "date_interrogatoire"),
            ("R_FIC_DROITS_01", " || ".join(f"!{dans(c, ['oui', 'non', 'inconnu'])}"
                                            for c in ["droits_miranda_lus", "avocat_demande", "avocat_present"]),
             "droits_miranda_lus"),
            ("R_FIC_RESUME_01", f'{s("resume")}.trim().isEmpty()', "doc_id"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("personne_interrogee", "id_String", vide_null("personne_interrogee"), False),
            ("statut_personne", "id_String", "row1.statut_personne", False),
            ("agence", "id_String", vide_null("agence"), False),
            ("date_interrogatoire", "id_String", vide_null("date_interrogatoire"), False),
            ("infraction", "id_String", vide_null("infraction"), False),
            ("droits_miranda_lus", "id_String", "row1.droits_miranda_lus", False),
            ("avocat_demande", "id_String", "row1.avocat_demande", False),
            ("avocat_present", "id_String", "row1.avocat_present", False),
            ("resume", "id_String", "row1.resume", False),
            ("modele", "id_String", "row1.modele", False),
        ],
    },
    {
        # Etape 2 : role de chaque locuteur selon les regles, le LLM et la verification (05 puis 05b_role_final.py)
        "label": "ETICS_08_Roles", "fichier": 'context.dossier_bd + "/roles_llm.csv"', "nom_fichier": "roles_llm.csv",
        "table": "ROLES_LLM", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "locuteur", "role_regles", "role_llm", "role_final", "source_role_final"],
        "controles": [
            ("R_ROL_ROLEREGLES_01", f"!{dans('role_regles', ROLES)}", "role_regles"),
            ("R_ROL_ROLELLM_01", f"!{dans('role_llm', ['enqueteur', 'interroge', 'avocat', 'autre'])}", "role_llm"),
            ("R_ROL_ROLEFINAL_01", f"!{dans('role_final', ['enqueteur', 'interroge', 'avocat', 'autre', 'inconnu'])}",
             "role_final"),
            ("R_ROL_SOURCE_01", f"!{dans('source_role_final', ['accord', 'verification'])}", "source_role_final"),
            # "accord" seulement si regles et LLM disent la meme chose, et c'est alors le role final
            ("R_ROL_SOURCE_02", f'{s("source_role_final")}.equals("accord") && '
                                f'!({s("role_regles")}.equals({s("role_llm")}) && '
                                f'{s("role_final")}.equals({s("role_llm")}))', "role_final"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("locuteur", "id_String", "row1.locuteur", False),
            ("role_regles", "id_String", "row1.role_regles", False),
            ("role_llm", "id_String", "row1.role_llm", False),
            ("role_final", "id_String", "row1.role_final", False),
            ("source_role_final", "id_String", "row1.source_role_final", False),
        ],
    },
    {
        # Etape 3 : 7 scores Detoxify par replique (03_moderation_toxicite.py). Regles R_MOD_* : a ajouter au dictionnaire.
        "label": "ETICS_09_Moderation", "fichier": 'context.dossier_bd + "/moderation_repliques.csv"',
        "nom_fichier": "moderation_repliques.csv", "table": "MODERATION_REPLIQUES", "action": "INSERT",
        "doc_id": "doc_id",
        "colonnes": ["replique_id", "doc_id", "role", *[f"score_{c}" for c in DETOX], "categorie_max", "score_max",
                     "nb_morceaux", "modele", "date_analyse"],
        "controles": [
            ("R_MOD_REPLIQUEID_01", f'!{s("replique_id")}.startsWith({s("doc_id")} + "_R")', "replique_id"),
            ("R_MOD_SCORES_01", " || ".join(f"!({entre_0_et_1('score_' + c)})" for c in DETOX), "score_toxicity"),
            ("R_MOD_CATEGORIEMAX_01", f"!{dans('categorie_max', DETOX)}", "categorie_max"),
            ("R_MOD_NBMORCEAUX_01", f"!{entier_positif('nb_morceaux')}", "nb_morceaux"),
        ],
        "sortie": [
            ("replique_id", "id_String", "row1.replique_id", False),
            ("doc_id", "id_String", "row1.doc_id", False),
            ("role", "id_String", vide_null("role"), False),
            *[(f"score_{c}", "id_BigDecimal", decimal(f"score_{c}"), False) for c in DETOX],
            ("categorie_max", "id_String", "row1.categorie_max", False),
            ("score_max", "id_BigDecimal", decimal("score_max"), False),
            ("nb_morceaux", "id_Integer", "Integer.parseInt(row1.nb_morceaux)", False),
            ("modele", "id_String", "row1.modele", False),
            ("date_analyse", "id_String", "row1.date_analyse", False),
        ],
    },
    {
        # Etape 3 : verdict Detoxify par interrogatoire. Regles R_TOX_*.
        "label": "ETICS_11_Toxicite", "fichier": 'context.dossier_bd + "/toxicite_documents.csv"',
        "nom_fichier": "toxicite_documents.csv", "table": "TOXICITE_DOCUMENTS", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "titre", "format_transcription", "verdict", "fiabilite", "nb_repliques_jugees",
                     "nb_score_fort", "nb_score_moyen", "taux_score_fort", "score_max_enqueteur",
                     *[f"max_{c}_enqueteur" for c in DETOX_ENQ], "max_toxicity_interroge",
                     "replique_la_plus_toxique", "modele", "seuils"],
        "controles": [
            ("R_TOX_VERDICT_01", f"!{dans('verdict', VERDICTS)}", "verdict"),
            ("R_TOX_NB_01", f"!{entier('nb_repliques_jugees')} || !{entier('nb_score_fort')} || "
                            f"!{entier('nb_score_moyen')}", "nb_repliques_jugees"),
            # un score fort (>= 0,5) est aussi un score moyen (>= 0,2)
            ("R_TOX_NB_02", f"Integer.parseInt({s('nb_score_fort')}) > Integer.parseInt({s('nb_score_moyen')})",
             "nb_score_fort"),
            ("R_TOX_SCOREMAX_01", f"!({entre_0_et_1('score_max_enqueteur')})", "score_max_enqueteur"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("titre", "id_String", "row1.titre", False),
            ("format_transcription", "id_String", vide_null("format_transcription"), False),
            ("verdict", "id_String", "row1.verdict", False),
            ("fiabilite", "id_String", "row1.fiabilite", False),
            ("nb_repliques_jugees", "id_Integer", "Integer.parseInt(row1.nb_repliques_jugees)", False),
            ("nb_score_fort", "id_Integer", "Integer.parseInt(row1.nb_score_fort)", False),
            ("nb_score_moyen", "id_Integer", "Integer.parseInt(row1.nb_score_moyen)", False),
            ("taux_score_fort", "id_BigDecimal", decimal("taux_score_fort"), False),
            ("score_max_enqueteur", "id_BigDecimal", decimal("score_max_enqueteur"), False),
            *[(f"max_{c}_enqueteur", "id_BigDecimal", decimal(f"max_{c}_enqueteur"), False) for c in DETOX_ENQ],
            ("max_toxicity_interroge", "id_BigDecimal", decimal("max_toxicity_interroge"), False),
            ("replique_la_plus_toxique", "id_String", vide_null("replique_la_plus_toxique"), False),
            ("modele", "id_String", "row1.modele", False),
            ("seuils", "id_String", "row1.seuils", False),
        ],
    },
    {
        # Etape 3 : tactiques reperees par le LLM (06). Regles R_TAC_*. L'identifiant est genere par Oracle.
        "label": "ETICS_12_Tactiques", "fichier": 'context.dossier_bd + "/tactiques_llm.csv"',
        "nom_fichier": "tactiques_llm.csv", "table": "TACTIQUES_LLM", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["replique_id", "doc_id", "categorie", "gravite", "justification", "citation", "modele"],
        "controles": [
            ("R_TAC_REPLIQUEID_01", f'!{s("replique_id")}.startsWith({s("doc_id")} + "_R")', "replique_id"),
            ("R_TAC_CATEGORIE_01", f"!{dans('categorie', CATEGORIES_TAC)}", "categorie"),
            ("R_TAC_GRAVITE_01", f'!{s("gravite")}.matches("[1-3]")', "gravite"),
            ("R_TAC_GRAVITE_02", f'{s("categorie")}.equals("affirmation_preuves") && {s("gravite")}.equals("3")',
             "gravite"),
            ("R_TAC_JUSTIFICATION_01", f'{s("justification")}.trim().isEmpty()', "replique_id"),
        ],
        "sortie": [
            ("replique_id", "id_String", "row1.replique_id", False),
            ("doc_id", "id_String", "row1.doc_id", False),
            ("categorie", "id_String", "row1.categorie", False),
            ("gravite", "id_Integer", "Integer.parseInt(row1.gravite)", False),
            ("justification", "id_String", "StringHandling.LEFT(row1.justification, 1000)", False),
            ("citation", "id_String", f'{s("citation")}.isEmpty() ? null : StringHandling.LEFT(row1.citation, 1000)',
             False),
            ("modele", "id_String", "row1.modele", False),
        ],
    },
    {
        # Etape 3 : verdict final par interrogatoire (LLM + Detoxify). Regles R_DFI_*.
        "label": "ETICS_13_Decision_finale", "fichier": 'context.dossier_bd + "/decision_finale.csv"',
        "nom_fichier": "decision_finale.csv", "table": "DECISION_FINALE", "action": "INSERT", "doc_id": "doc_id",
        "colonnes": ["doc_id", "verdict_final", "verdict_moderation", "nb_tactiques", "gravite_max",
                     "nb_tactiques_graves", "tactiques_reperees", "modele_llm"],
        "controles": [
            ("R_DFI_VERDICT_01", f"!{dans('verdict_final', VERDICTS)}", "verdict_final"),
            ("R_DFI_GRAVITE_01", f'!{s("gravite_max")}.matches("[0-3]")', "gravite_max"),
            # meme regle que 06 (fixee apres l'annotation) : gravite 3 -> toxique, 2 -> mauvais, 0 ou 1 -> bon
            ("R_DFI_VERDICT_02", f'({s("gravite_max")}.equals("3") && !{s("verdict_final")}.equals("toxique")) || '
                                 f'({s("gravite_max")}.equals("2") && !{s("verdict_final")}.equals("mauvais")) || '
                                 f'({s("gravite_max")}.matches("[01]") && !{s("verdict_final")}.equals("bon"))',
             "verdict_final"),
            ("R_DFI_NB_01", f"!{entier('nb_tactiques')} || !{entier('nb_tactiques_graves')}", "nb_tactiques"),
        ],
        "sortie": [
            ("doc_id", "id_String", "row1.doc_id", False),
            ("verdict_final", "id_String", "row1.verdict_final", False),
            ("verdict_moderation", "id_String", vide_null("verdict_moderation"), False),
            ("nb_tactiques", "id_Integer", "Integer.parseInt(row1.nb_tactiques)", False),
            ("gravite_max", "id_Integer", "Integer.parseInt(row1.gravite_max)", False),
            ("nb_tactiques_graves", "id_Integer", "Integer.parseInt(row1.nb_tactiques_graves)", False),
            ("tactiques_reperees", "id_String", f'{s("tactiques_reperees")}.isEmpty() ? null : '
                                                'StringHandling.LEFT(row1.tactiques_reperees, 1000)', False),
            ("modele_llm", "id_String", vide_null("modele_llm"), False),
        ],
    },
]

# Ordre de suppression : enfants puis parents (les tables de resultats doivent etre vides, sinon les cles
# etrangeres bloquent la suppression : c'est voulu, on ne perd jamais un resultat d'analyse par erreur)
VIDER = ["REJETS_CHARGEMENT", "DECISION_FINALE", "TACTIQUES_LLM", "TOXICITE_DOCUMENTS", "MODERATION_REPLIQUES",
         "ROLES_LLM", "FICHES_LLM", "METADONNEES", "PROBLEMES_QUALITE", "DECISIONS",
         "REPLIQUES", "LOCUTEURS", "DOCUMENTS"]


def meta_nom(spec):
    """Nom de la metadonnee du referentiel pour le fichier du job (ex. csv_documents)."""
    return "csv_" + spec["nom_fichier"].replace(".csv", "")


def variables_et_rejets(spec):
    regle = chaine_ternaire([(c, q(r)) for r, c, _ in spec["controles"]], "null")
    valeur = chaine_ternaire([(f'"{r}".equals(Var.regle)', s(col)) for r, _, col in spec["controles"]], '""')
    variables = [("regle", "id_String", regle), ("valeur", "id_String", f"StringHandling.LEFT({valeur}, 1000)")]
    rejets = [("doc_id", "id_String", f"row1.{spec['doc_id']}"),
              ("table_cible", "id_String", q(spec["table"])),
              ("regle", "id_String", "Var.regle"),
              ("valeur_rejetee", "id_String", "Var.valeur")]
    return variables, rejets


def job_chargement(spec):
    variables, rejets = variables_et_rejets(spec)
    ok = [(c, t, e) for c, t, e, _ in spec["sortie"]]
    nom = spec["table"].lower()
    nodes = [
        oracle_connection(96, 32),
        file_input("tFileInputDelimited_1", spec["nom_fichier"], spec["fichier"], spec["colonnes"], 96, 160,
                   meta=meta_nom(spec)),
        tmap("tMap_1", "row1", spec["colonnes"], variables,
             [(f"{nom}_ok", "Var.regle == null", ok), (f"{nom}_rejets", "Var.regle != null", rejets)], 352, 160),
        oracle_output("tDBOutput_1", spec["table"], spec["table"], spec["action"],
                      [(c, t, k) for c, t, _, k in spec["sortie"]], 640, 64),
        oracle_output("tDBOutput_2", "REJETS_CHARGEMENT", "REJETS_CHARGEMENT", "INSERT",
                      [(c, t, False) for c, t, _ in rejets], 640, 288),
    ]
    conns = [on_subjob_ok(1, CONNEXION, "tFileInputDelimited_1"),
             connection("row1", "tFileInputDelimited_1", "tMap_1"),
             connection(f"{nom}_ok", "tMap_1", "tDBOutput_1", output_id=1),
             connection(f"{nom}_rejets", "tMap_1", "tDBOutput_2", output_id=2)]
    return process(nodes, conns, [CONNEXION, "tFileInputDelimited_1"])


def job_demo_rejets():
    """Demonstration : les memes controles que ETICS_01_Documents, appliques a l'ancienne extraction (bd_avant/,
    chemins Windows). Aucune ecriture dans Oracle : les lignes valides et les rejets s'affichent dans la console,
    et les rejets sont aussi ecrits dans talend/demo_rejets_documents.csv."""
    spec = JOBS[0]
    variables, rejets = variables_et_rejets(spec)
    valides = [("doc_id", "id_String", "row1.doc_id"), ("type_document", "id_String", "row1.type_document"),
               ("fichier_local", "id_String", "row1.fichier_local")]
    contexte = [(n, t, str(ROOT / "bd_avant") if n == "dossier_bd" else v) for n, t, v in CONTEXTE
                if not n.startswith("ora_")]
    nodes = [
        file_input("tFileInputDelimited_1", "documents.csv (bd_avant)", spec["fichier"], spec["colonnes"], 96, 160,
                   meta=meta_nom(spec)),
        tmap("tMap_1", "row1", spec["colonnes"], variables,
             [("valides", "Var.regle == null", valides),
              ("rejets", "Var.regle != null", rejets),
              ("rejets_fichier", "Var.regle != null", rejets)], 352, 160),
        log_row("tLogRow_1", "Lignes valides", valides, 640, 32),
        log_row("tLogRow_2", "Lignes rejetees", rejets, 640, 160),
        file_output("tFileOutputDelimited_1", "demo_rejets_documents.csv",
                    'context.dossier_bd + "/../talend/demo_rejets_documents.csv"', rejets, 640, 288),
    ]
    conns = [connection("row1", "tFileInputDelimited_1", "tMap_1"),
             connection("valides", "tMap_1", "tLogRow_1", output_id=1),
             connection("rejets", "tMap_1", "tLogRow_2", output_id=2),
             connection("rejets_fichier", "tMap_1", "tFileOutputDelimited_1", output_id=3)]
    return process(nodes, conns, ["tFileInputDelimited_1"], contexte)


def job_vider():
    bloc = "BEGIN " + " ".join(f"DELETE FROM {t};" for t in VIDER) + " COMMIT; END;"
    nodes = [oracle_connection(96, 32), oracle_row("tDBRow_1", "Vider les tables ETICS", bloc, 96, 160)]
    return process(nodes, [on_subjob_ok(1, CONNEXION, "tDBRow_1")], [CONNEXION, "tDBRow_1"])


def job_principal(enfants):
    nodes, conns = [], []
    for i, label in enumerate(enfants, 1):
        nodes.append(run_job(f"tRunJob_{i}", label, 96 + 224 * ((i - 1) % 4), 64 + 128 * ((i - 1) // 4)))
        if i > 1:
            conns.append(on_subjob_ok(i - 1, f"tRunJob_{i - 1}", f"tRunJob_{i}"))
    return process(nodes, conns, [f"tRunJob_{i}" for i in range(1, len(enfants) + 1)])


def ecrire(dest, label, contenu, purpose, description):
    (dest / f"{label}_0.1.item").write_text(contenu, encoding="utf-8")
    (dest / f"{label}_0.1.properties").write_text(properties(label, purpose, description), encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    dest = PROJECT_DIR / "process" / DOSSIER_TALEND
    dest.mkdir(parents=True)
    shutil.copy(TALEND_PROJECT, PROJECT_DIR / "talend.project")

    ecrire(dest, "ETICS_00_Vider", job_vider(), "Vider les tables avant rechargement",
           "Supprime le contenu de " + ", ".join(VIDER) + " (enfants puis parents).")
    for spec in JOBS:
        ecrire(dest, spec["label"], job_chargement(spec), f"Charger {spec['table']} avec controles",
               f"Lit {spec['nom_fichier']}, applique les controles (C) du dictionnaire ligne par ligne, "
               f"charge {spec['table']} et envoie les lignes refusees dans REJETS_CHARGEMENT.")
    enfants = ["ETICS_00_Vider"] + [spec["label"] for spec in JOBS]
    ecrire(dest, "ETICS_10_Principal", job_principal(enfants), "Chargement complet ETICS",
           "Enchaine " + ", ".join(enfants) + " ; le contexte (mot de passe compris) est transmis aux jobs enfants.")
    ecrire(dest, "ETICS_20_Demo_Rejets", job_demo_rejets(), "Demonstration des controles et des rejets",
           "Applique les controles de DOCUMENTS a l'ancienne extraction (bd_avant, chemins Windows) : "
           "affiche les rejets dans la console et les ecrit dans talend/demo_rejets_documents.csv. "
           "N'ecrit rien dans Oracle.")

    # Metadonnees du referentiel : un schema par fichier CSV (Metadata > File delimited > ETICS)
    meta_dir = PROJECT_DIR / "metadata" / "fileDelimited" / DOSSIER_TALEND
    meta_dir.mkdir(parents=True)
    for spec in JOBS:
        nom = meta_nom(spec)
        chemin = str(ROOT / ("documents" if spec["nom_fichier"].startswith("catalogue") else "bd") / spec["nom_fichier"])
        (meta_dir / f"{nom}_0.1.item").write_text(metadata_item(nom, chemin, spec["colonnes"]), encoding="utf-8")
        (meta_dir / f"{nom}_0.1.properties").write_text(
            metadata_properties(nom, f"Schema du fichier {spec['nom_fichier']} (colonnes lues en texte, "
                                     f"converties dans le tMap apres controle)"), encoding="utf-8")

    archive = shutil.make_archive(str(ROOT / "talend" / "ETICS_jobs_talend"), "zip", OUT)
    print("Jobs generes dans", dest)
    for f in sorted(dest.glob("*.item")):
        print("  ", f.name)
    for f in sorted((PROJECT_DIR / "metadata").rglob("*.item")):
        print("  ", f.relative_to(PROJECT_DIR))
    print("Archive :", archive)


if __name__ == "__main__":
    main()
