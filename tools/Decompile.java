// Decompiles the functions that contain the given offsets (hex, from the image base). Bounds come from .pdata.
// Arguments: OUT_DIR RVA...
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.symbol.*;
import java.nio.*;
import java.nio.file.*;

public class Decompile extends GhidraScript {
    public void run() throws Exception {
        String[] a = getScriptArgs();
        MemoryBlock b = currentProgram.getMemory().getBlock(".pdata");
        byte[] d = new byte[(int) b.getSize()];
        b.getBytes(b.getStart(), d);
        ByteBuffer q = ByteBuffer.wrap(d).order(ByteOrder.LITTLE_ENDIAN);
        Address base = currentProgram.getImageBase();
        DecompInterface dec = new DecompInterface();
        dec.openProgram(currentProgram);
        for (int k = 1; k < a.length; k++) {
            long at = Long.parseLong(a[k].replace("0x", ""), 16), lo = at, hi = 0;
            for (int i = 0; i + 12 <= d.length; i += 12)
                if (q.getInt(i) <= at && at < q.getInt(i + 4)) { lo = q.getInt(i); hi = q.getInt(i + 4); break; }
            Address s = base.add(lo);
            AddressSet body = hi > 0 ? new AddressSet(s, base.add(hi - 1)) : null;
            new DisassembleCommand(s, body, true).applyTo(currentProgram, monitor);
            Function f = getFunctionAt(s);
            if (f == null) f = createFunction(s, null);
            if (f == null) { println("RESULT " + a[k] + " no function"); continue; }
            DecompileResults r = dec.decompileFunction(f, 120, monitor);
            StringBuilder t = new StringBuilder(String.format("// build 1.0.2.1, function 0x%x to 0x%x%n// direct calls:", lo, hi));
            AddressSetView all = body != null ? body : f.getBody();
            java.util.TreeSet<Address> calls = new java.util.TreeSet<>();
            for (Instruction i : currentProgram.getListing().getInstructions(all, true))
                if (i.getFlowType().isCall()) for (Address c : i.getFlows()) calls.add(c);
            for (Address c : calls) t.append(String.format(" 0x%x", c.subtract(base)));
            t.append("\n").append(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed: " + r.getErrorMessage()).append("\n// listing\n");
            for (Instruction i : currentProgram.getListing().getInstructions(all, true)) t.append(i.getAddress()).append("  ").append(i).append("\n");
            Path p = Paths.get(a[0], String.format("%08x.c", lo));
            Files.writeString(p, t.toString());
            println("RESULT " + a[k] + " -> " + p.getFileName() + " " + t.length() + " characters");
        }
    }
}
