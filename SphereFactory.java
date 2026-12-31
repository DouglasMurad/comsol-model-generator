import com.comsol.model.*;
import com.comsol.model.util.ModelUtil;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

// Input rows contain radius in micrometres, relative permittivity,
// centre x in micrometres and applied field in MV/m.
public class SphereFactory {
    static final String[] KEYS = {"radius_um", "eps_s", "centre_um", "field_mv"};
    static final String TAG = "Sphere";

    static Model build(String[] values) {
        Model m = ModelUtil.create(TAG);
        for (int i=0; i<KEYS.length; i++) m.param().set(KEYS[i], values[i]);
        m.modelNode().create("comp1");
        m.geom().create("geom1", 3);
        GeomSequence g = m.geom("geom1");
        g.lengthUnit("um");
        g.feature().create("blk1", "Block");
        g.feature("blk1").set("size", new double[]{6,6,6});
        g.feature("blk1").set("pos", new double[]{-3,-3,-3});
        g.feature().create("sph1", "Sphere");
        g.feature("sph1").set("r", "radius_um");
        g.feature("sph1").set("pos", new String[]{"centre_um","0","0"});
        g.run();
        m.material().create("mat1", "Common");
        m.material("mat1").propertyGroup("def").set("relpermittivity", "1");
        m.material().create("mat2", "Common");
        m.material("mat2").selection().set(2);
        m.material("mat2").propertyGroup("def").set("relpermittivity", "eps_s");
        m.physics().create("es", "Electrostatics", "geom1");
        m.physics("es").create("pot1", "ElectricPotential", 2);
        m.physics("es").feature("pot1").selection().set(new int[]{1,2,3,4,5,14});
        String distance = "sqrt((x-centre_um*1[um])^2+y^2+z^2)";
        String potential = "-field_mv*1[V/um]*z*(1-(eps_s-1)/(eps_s+2)"
                         + "*(radius_um*1[um]/" + distance + ")^3)";
        m.physics("es").feature("pot1").set("V0", potential);
        m.mesh().create("mesh1", "geom1");
        MeshSequence mesh = m.mesh("mesh1");
        mesh.feature().create("size1", "Size");
        mesh.feature("size1").selection().geom("geom1",3);
        mesh.feature("size1").selection().set(2);
        mesh.feature("size1").set("custom", "on");
        mesh.feature("size1").set("hmaxactive", "on");
        mesh.feature("size1").set("hmax", "0.13*radius_um");
        mesh.feature().create("tet1","FreeTet");
        m.study().create("std1");
        m.study("std1").feature().create("stat","Stationary");
        return m;
    }

    static void check(Model m, String[] values) {
        for (int i=0; i<KEYS.length; i++)
            if (m.param().evaluate(KEYS[i]) != Double.parseDouble(values[i]))
                throw new IllegalStateException(KEYS[i]);
        GeomSequence g = m.geom("geom1");
        int[] counts = g.getNEntities();
        if (counts[3]!=2 || counts[2]!=14 ||
            !"radius_um".equals(g.feature("sph1").getString("r")) ||
            !Arrays.equals(g.feature("sph1").getStringArray("pos"),
                           new String[]{"centre_um","0","0"}) ||
            !Arrays.equals(m.material("mat2").selection().entities(3), new int[]{2}) ||
            m.sol().tags().length != 0)
            throw new IllegalStateException("Unexpected geometry, selection or solution");
    }

    static double centre(Model m, double x) {
        m.mesh("mesh1").run();
        m.study("std1").run();
        m.result().numerical().create("sample", "Interp");
        NumericalFeature n = m.result().numerical("sample");
        n.set("data", "dset1");
        n.set("coord", new double[][]{{x},{0},{0}});
        n.set("expr", new String[]{"es.normE"});
        return n.getData()[0][0][0];
    }

    public static void main(String[] args) throws Exception {
        boolean solve = Files.exists(Paths.get("verify.flag"));
        int i = 0;
        for (String line : Files.readAllLines(Paths.get("jobs.txt"), StandardCharsets.UTF_8)) {
            String[] values = line.split(",");
            String name = "case_" + (++i);
            String path = Paths.get(name + ".mph").toAbsolutePath().toString();
            try {
                Model m = build(values);
                m.save(path);
                ModelUtil.remove(TAG);
                m = ModelUtil.load(TAG, path);
                check(m, values);
                String result = solve ? Double.toString(centre(m, Double.parseDouble(values[2]))) : "OK";
                Files.write(Paths.get(name + ".check"), result.getBytes(StandardCharsets.UTF_8));
            } finally {
                ModelUtil.remove(TAG);
            }
        }
    }
}
